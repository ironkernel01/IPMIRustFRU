// appdefs.rs - every setting of the application port (APP_UART and its protocol) in one file.
//
// This is the file to edit when you adapt the application port. The rest of the IPMC is configured
// in crates/ipmc-defs/src/defs.rs. The rules are the same in both files: one `pub const` per value,
// plain text without escapes, and a check in crates/ipmc-defs/src/lib.rs that stops the build when
// a value is out of range. The bench tools read this file through tools/defs.py.
//
// `ipmc-defs` mounts this file, so the UART driver, the runtime, the bootloader and this crate all
// read the same values (`ipmc_defs::IPMC_APP_...`, here also `crate::appdefs::IPMC_APP_...`).

// ---- one direction at a time, or both ----

/// Duplex -- whether a serial port listens while it sends.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Duplex {
    /// The receiver is off while the port sends. The sender waits for the prompt.
    Half,
    /// The port sends and receives at the same time.
    Full,
}

/// Duplex::Half = the port does not listen while it sends (the default); Duplex::Full = it does
/// both at once.
///
/// Why half duplex is the default:
/// - The port can hear itself. With no payload driving RX, only the processor's weak internal
///   pull-up (about 40 kOhm) holds the line high, so a small leak from TX to RX is enough. On the
///   NUCLEO bench (12-15-2026) RX followed TX, and the start-up banner alone caused 635 false
///   receive errors in eight resets, all but three of them while the port was sending. In half
///   duplex the same board showed none.
/// - Nothing useful is lost. The protocol is one request, then one answer, so a payload has no
///   reason to send while the IPMC is answering.
/// - It needs no extra part and no wiring: an external pull-up (about 4.7 kOhm) or a connected
///   payload holds the line better, but the firmware cannot count on either.
///
/// What changes in half duplex:
/// - A payload sends its next request after it has seen the prompt (`IPMC_APP_PROMPT`), not while
///   the answer is still arriving. Anything it sends during an answer is ignored.
/// - The echo comes back as one piece when the line ends, not letter by letter: echoing each letter
///   would switch the receiver off in the middle of the request. The text is the same in both modes.
///
/// Choose Duplex::Full when the payload drives RX all the time and you want each letter echoed as
/// it is typed, or requests queued while an answer is still going out.
///
/// The console (CLI) and the bootloader are always full duplex; this setting does not touch them.
/// Half duplex does not go together with the RTS/CTS handshake (`IPMC_APP_UART_FLOW`).
pub const IPMC_APP_DUPLEX: Duplex = Duplex::Half;

// ---- the UART ----

/// true = the application port APP_UART (USART1: TX PB6, RX PB7, CTS PA11, RTS PA12) runs; false =
/// USART1 off, its pins parked
pub const IPMC_APP_UART_ENABLE: bool = true;
/// application port baud rate, 8N1
pub const IPMC_APP_UART_BAUD: u32 = 115_200;
/// true = RTS/CTS hardware handshake on PA12/PA11 (needs Duplex::Full); false = TX/RX only
pub const IPMC_APP_UART_FLOW: bool = false;
/// application port RX ring, bytes; power of two; at least one application line (IPMC_APP_LINE_MAX
/// + 2)
pub const IPMC_APP_UART_RX_BUF: usize = 256;
/// application port TX ring, bytes; power of two, 512..=16384; an answer longer than the ring
/// leaves in pieces (the firmware copies what fits on each main-loop pass)
pub const IPMC_APP_UART_TX_BUF: usize = 1024;
/// name the firmware and the bootloader print for the application UART (USART1); same rules as
/// IPMC_CONSOLE_UART_NAME
pub const IPMC_APP_UART_NAME: &str = "APP";

// ---- requests ----

/// longest application port request line, bytes (16..=IPMC_APP_UART_RX_BUF - 3);
/// IPMC_APP_UART_RX_BUF holds at least one
pub const IPMC_APP_LINE_MAX: usize = 128;
/// most application port bytes one main-loop pass takes (1..=IPMC_APP_UART_RX_BUF)
pub const IPMC_APP_BYTES_PER_POLL: usize = 32;
/// longest tag of a request, letters or digits after the `#` (1..=16); tools/app-port/app_cli.py
/// accepts tags of 1 to 8
pub const IPMC_APP_TAG_MAX: usize = 8;
/// true = the application port may FRU SET the per-unit FRU fields and run IPMI Write FRU Data; false =
/// FRU SET and IPMI Write FRU Data (NetFn 0Ah, command 12h) answer ERROR WRITE_DISABLED and do not
/// run, FRU GET and the other IPMI requests (FRU Control, Set IPMB State, Set Event Receiver) still run, as
/// from the Chassis Manager
pub const IPMC_APP_FRU_WRITE: bool = true;

// ---- answers ----

/// application port prompt (USART1), printed after the banner and after every answer; the payload
/// CPU skips every line that starts with it (1..=16 printable ASCII bytes, the last one a space)
pub const IPMC_APP_PROMPT: &str = "APP> ";
/// protocol version that INFO and the banner report; raise it when an existing request or answer
/// changes its text (a new command does not)
pub const IPMC_APP_PROTOCOL_VERSION: u32 = 2;
/// most bytes of a request that an error sentence quotes; a longer text is cut and ends in `...`
/// (1..=IPMC_APP_LINE_MAX)
pub const IPMC_APP_QUOTE_MAX: usize = 32;
/// room for the fixed words of one error sentence, bytes (the longest today is 66); a longer
/// sentence loses its end
pub const IPMC_APP_SENTENCE_MAX: usize = 96;
/// room for the code word of an ERROR line, bytes (the longest today, ANSWER_TOO_LONG, has 15)
pub const IPMC_APP_CODE_MAX: usize = 24;
/// longest text of one FRU field, bytes. Fixed by the IPMI FRU format (the length field has 6
/// bits), not a setting to tune; it sizes the answer buffer.
pub const IPMC_APP_FIELD_TEXT_MAX: usize = 63;
