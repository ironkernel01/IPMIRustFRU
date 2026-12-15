// app_port.rs - the firmware side of the application port (APP_UART, USART1): moves bytes between
// the UART rings and the ipmc-app protocol, and gives that protocol its view of the board.
//
// The protocol (line editor, commands, answers) lives in crates/ipmc-app and never touches
// hardware. This file does the three things the crate leaves to the firmware:
//   1. `AppPort::poll` takes bytes from the application port (`SerialPort::getc`) and gives each to
//      `ipmc_app::serve`, which appends the echo and, when a line ends, the answer and the prompt
//      to one output buffer. The buffer drains into the UART TX ring a few bytes per pass, with
//      no wait (see "Time" below). The start-up banner goes out through the same buffer.
//   2. `LinkHost` implements `ipmc_app::AppHost` over the IPMB link layer: the dispatch context
//      (addresses, FRU image, FRU state, latest sensor snapshot), the flash log status, the live
//      NVMRO pin, the command names of the capture log and the clock. A new application
//      command that needs more board data adds its method to `AppHost` and its body here.
//   3. Every request line and the final line of every answer go into the capture log as text
//      lines (`app request <line>`, `app answer <line>`), cut as the log cuts any text line.
//
// Time. A person reads the output, so nothing is dropped, and the main loop never waits for the
// UART: an answer of up to ANSWER_MAX (1280 with the default table) bytes is formatted into `out`, then `drain` copies
// what the TX ring takes (`SerialPort::write`, which never waits) and keeps a cursor for the rest. While
// output is pending the port takes no new bytes, so one request is answered at a time and the
// output order is the request order. One pass does at most IPMC_APP_BYTES_PER_POLL bytes of
// input and stops after one answer. Formatting the answer is the work of that pass, estimated
// from the code (not measured on the board; the main session measures it) at up to about 1 ms for
// HELP or FRU FIELDS, while FRU SET and IPMI run their whole work in their pass; the 111 ms the
// longest answer needs on the wire (1280 bytes at 115200 baud) is spent in the UART interrupt,
// not in the main loop. The IPMB service therefore waits at most one such pass per loop turn.
// With flow control on (IPMC_APP_UART_FLOW) and the payload CPU holding CTS closed, the output
// stays pending and the receive ring fills; a full ring then holds the sender off (RTS
// deasserted), so only the byte already in flight can be lost, and the port counts that loss and
// answers the next line end `LINE_DAMAGED`. Without flow control a sender that fills the ring
// loses bytes, with the same answer. A byte received with a framing, noise or parity error
// counts as lost: its line gets the same answer and does not run.
//
// Half duplex (the default, appdefs.rs IPMC_APP_DUPLEX): the UART driver switches the receiver off
// from the first byte of output to the last and drops what waits in the receive ring, so the port
// does not hear itself. `ipmc_app::serve` therefore holds the echo back until the line ends: output
// starts only when the whole request is in. Bytes a payload sends during an answer are ignored; it
// sends its next request after the prompt. This file is the same for both modes: it passes
// `SerialPort::duplex` on.
//
// Ownership: the board's UART driver owns the application port and its rings; this file only reads and
// writes through the `SerialPort` handle it holds. The per-unit FRU fields are written through the same path as a
// Write FRU Data from the Chassis Manager: `IpmbLink::set_unit_field` edits the RAM image and
// marks it dirty, and `IpmbLink::service_fru_log` saves it. There is no second writer.
//
// Nothing here runs in an interrupt handler.

use core::fmt;

use ipmc_app::{
    answer_final_line, banner, serve, AnswerBuf, AppError, AppHost, Fed, IpmiData, LineEditor,
    SaveState, Status, ANSWER_MAX,
};
use ipmc_boot::request::Interface;
use ipmc_core::fru_state::State;
use ipmc_core::link::LocalError;
use ipmc_core::names::Names;
use ipmc_fru::{FieldError, FruField};

use ipmc_hal::board::Board;
use ipmc_hal::serial::SerialPort;
use ipmc_hal::system::Straps;
use ipmc_hal::time::Clock;

use crate::link::IpmbLink;

/// ENABLED -- the application port is built in (appdefs.rs IPMC_APP_UART_ENABLE).
pub const ENABLED: bool = ipmc_defs::IPMC_APP_UART_ENABLE;

/// DUPLEX_WORD -- the mode of the port in the start-up banner (appdefs.rs IPMC_APP_DUPLEX).
pub const DUPLEX_WORD: &str = match ipmc_defs::IPMC_APP_DUPLEX {
    ipmc_defs::Duplex::Half => "half",
    ipmc_defs::Duplex::Full => "full",
};

/// LINE_MAX -- longest request line, bytes (appdefs.rs IPMC_APP_LINE_MAX).
const LINE_MAX: usize = ipmc_defs::IPMC_APP_LINE_MAX;

/// BYTES_PER_POLL -- most bytes one main-loop pass takes (appdefs.rs IPMC_APP_BYTES_PER_POLL).
const BYTES_PER_POLL: usize = ipmc_defs::IPMC_APP_BYTES_PER_POLL;

/// AppPort -- the line editor, the output buffer and its cursor; the main loop calls `poll` every
/// pass.
pub struct AppPort<B: Board> {
    /// The application port (APP_UART).
    pub(crate) port: B::App,
    /// The clock `Status::uptime_s` reads.
    clock: B::Clock,
    /// The strap pins `Status::nvmro` reads (live).
    straps: B::Straps,
    /// The firmware version text `AppHost::version` answers.
    version: &'static str,
    editor: LineEditor<LINE_MAX>,
    /// `SerialPort::counters().lost()` at the last poll that looked: a move means bytes were lost since.
    lost_seen: u32,
    /// Output waiting for the TX ring: the echo, the answer, the prompt, or the banner.
    out: AnswerBuf<ANSWER_MAX>,
    /// Bytes of `out` already copied to the TX ring.
    sent: usize,
    /// The banner went out.
    started: bool,
}

impl<B: Board> AppPort<B> {
    /// new -- an idle port over the application port `port`; `version` is the firmware version
    /// text.
    pub const fn new(
        port: B::App,
        clock: B::Clock,
        straps: B::Straps,
        version: &'static str,
    ) -> Self {
        AppPort {
            port,
            clock,
            straps,
            version,
            editor: LineEditor::new(),
            lost_seen: 0,
            out: AnswerBuf::new(),
            sent: 0,
            started: false,
        }
    }

    /// poll -- one main-loop pass. The first pass with the port up queues the banner. When the
    /// port lost bytes since the previous pass, discards everything in the UART RX ring and marks
    /// the editor damaged: the next line end is answered `ERROR LINE_DAMAGED` and not run, lines
    /// after it run normally (ipmc-app lib.rs). Output still pending from an earlier pass is
    /// copied to the TX ring first and, while any is left, no new byte is taken. Then takes at
    /// most BYTES_PER_POLL bytes and answers at most one request line: the pass ends after the
    /// answer, so a payload CPU that sends many requests cannot hold the IPMB link service off.
    /// Does nothing when the port is off or did not start.
    pub fn poll(&mut self, link: &mut IpmbLink<B>, payload_power: bool) {
        if !ENABLED || !self.port.is_up() {
            return;
        }
        self.poll_pass(link, payload_power);
        // A Cold Reset asked for from this port waits for its own answer: the link's reset gate
        // counts the output still in `out` or in the TX ring as "not idle".
        link.set_app_output_pending(self.sent < self.out.len() || self.port.tx_pending());
    }

    /// poll_pass -- the work of one `poll` pass, with the port up.
    fn poll_pass(&mut self, link: &mut IpmbLink<B>, payload_power: bool) {
        if !self.started {
            self.started = true;
            // The banner fits the empty buffer.
            let _ = banner(
                &LinkHost {
                    link: &mut *link,
                    payload_power,
                    clock: &self.clock,
                    straps: &self.straps,
                    version: self.version,
                },
                &mut self.out,
            );
        }
        self.check_loss(link);
        if self.drain() {
            return;
        }
        for _ in 0..BYTES_PER_POLL {
            let Some(byte) = self.port.getc() else {
                break;
            };
            // The UART interrupt can lose a byte while this loop runs. Looking after every byte
            // taken and before it is served: a loss found now discards the byte in hand as well
            // (it can be the line end of the damaged line, or of a line before it, so it is not
            // trusted) and ends the pass. The editor stays damaged until a line end that arrives
            // after the discard, so the suffix of a damaged line never runs as a request.
            if self.check_loss(link) {
                break;
            }
            let served = serve(
                &mut self.editor,
                self.port.duplex(),
                byte,
                &mut LinkHost {
                    link: &mut *link,
                    payload_power,
                    clock: &self.clock,
                    straps: &self.straps,
                    version: self.version,
                },
                &mut self.out,
            );
            match &served.fed {
                Fed::Nothing => continue,
                Fed::Empty => {}
                Fed::Line(line) => link.log_text(format_args!("app request {line}")),
                Fed::TooLong => link.log_text(format_args!(
                    "app request (line longer than {LINE_MAX} bytes)"
                )),
                Fed::BadChar => link.log_text(format_args!("app request (not printable ASCII)")),
                Fed::Damaged(lost) => link.log_text(format_args!(
                    "app request (damaged, {lost} bytes lost or damaged)"
                )),
            }
            if let Some(line) = answer_final_line(&self.out, served.answer_at) {
                link.log_text(format_args!("app answer {line}"));
            }
            break;
        }
        self.drain();
    }

    /// check_loss -- when the port lost bytes since the last look, discards everything in the UART
    /// RX ring, marks the editor damaged and returns true. The loss is not tied to a line: the
    /// byte can be anywhere in the ring, so every byte waiting is dropped and the line editor
    /// resynchronises at the first line end that arrives afterwards. A caller that holds a byte
    /// taken before the loss was seen drops it too.
    fn check_loss(&mut self, link: &mut IpmbLink<B>) -> bool {
        let lost_now = self.port.counters().lost();
        let moved = lost_now.wrapping_sub(self.lost_seen);
        if moved > 0 {
            self.port.discard_rx();
            self.editor.damage(moved);
            self.lost_seen = lost_now;
            link.log_text(format_args!(
                "app port lost or damaged {moved} bytes, ring discarded"
            ));
        }
        moved > 0
    }

    /// drain -- copies what the TX ring takes of the pending output (never waits); true while
    /// output is left. The buffer is reused once everything is copied.
    fn drain(&mut self) -> bool {
        let rest = self.out.as_bytes().get(self.sent..).unwrap_or(&[]);
        self.sent += self.port.write(rest);
        if self.sent < self.out.len() {
            return true;
        }
        self.out.clear();
        self.sent = 0;
        false
    }
}

/// LinkHost -- the board as `ipmc-app` sees it, over the IPMB link layer.
struct LinkHost<'a, B: Board> {
    link: &'a mut IpmbLink<B>,
    /// PWR_EN is asserted (`Sensing::payload_power_on`), read by the caller at the pass.
    payload_power: bool,
    clock: &'a B::Clock,
    straps: &'a B::Straps,
    version: &'static str,
}

impl<B: Board> AppHost for LinkHost<'_, B> {
    fn version(&self) -> &'static str {
        self.version
    }

    fn status(&self) -> Status {
        let dispatch = self.link.dispatch();
        Status {
            ipmb_addr: dispatch.addr.ipmb_address,
            ga: dispatch.addr.ga,
            power: dispatch.sensors.power,
            health: dispatch.sensors.health,
            nvmro: self.straps.nvmro_asserted(),
            uptime_s: self.clock.seconds(),
            payload_power: self.payload_power,
        }
    }

    fn fru_state(&self) -> State {
        self.link.dispatch().fru_state.state()
    }

    fn unit_field(&self, f: FruField, out: &mut dyn fmt::Write) -> Result<(), FieldError> {
        ipmc_fru::write_unit_field(self.link.dispatch().fru.bytes(), f, out)
    }

    fn set_unit_field(&mut self, f: FruField, value: &str) -> Result<(), FieldError> {
        self.link.set_unit_field(f, value)
    }

    fn ipmi(&mut self, netfn: u8, cmd: u8, data: &[u8]) -> Result<(u8, IpmiData), AppError> {
        let reply = self
            .link
            .local(netfn, cmd, data)
            .map_err(|error| match error {
                LocalError::TooLong => AppError::TooLong,
                LocalError::Dispatch => AppError::Dispatch,
            })?;
        let data = IpmiData::from_slice(reply.data()).ok_or(AppError::TooLong)?;
        Ok((reply.completion_code(), data))
    }

    fn command_name(&self, netfn: u8, cmd: u8) -> Option<&'static str> {
        self.link.names().command(netfn, cmd)
    }

    fn save_state(&self) -> SaveState {
        if self.link.fru_log_status().is_none() {
            SaveState::LogOff
        } else if self.link.fru_unsaved() {
            SaveState::Pending
        } else {
            SaveState::Saved
        }
    }

    fn request_bootloader(&mut self) {
        self.link.request_bootloader(Interface::App);
    }
}
