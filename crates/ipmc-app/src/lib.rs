//! ipmc-app - the application port protocol: what a payload CPU on the application UART can ask
//! the IPMC, and how the IPMC answers.
//!
//! This crate is also the example an engineer extends with their own commands. It carries more
//! prose than the other crates on purpose; read this page top to bottom once and the rest of the
//! crate is easy to follow. It is self-contained: it does not depend on `ipmc-menu`, and it may
//! repeat code of other crates (PLAN decision 27).
//!
//! # What the port is for
//!
//! The application UART (APP_UART, USART1 on the NUCLEO-F401RE) connects the IPMC to the payload
//! CPU on the same board. Through it the payload CPU
//!
//! - asks for the IPMC status and the FRU state,
//! - runs IPMI requests locally, as if the Chassis Manager had sent them (customer specific
//!   IPMI to payload commands start here), and
//! - reads and writes the thirteen FRU fields (manufacturer, product name, serial
//!   number, part number and file ID of the board; the manufacturing date; manufacturer, name,
//!   part number, version, serial number, asset tag and file ID of the product) at the first boot
//!   of a real system.
//!
//! The FRU image reserves room for those fields (the `IPMC_FRU_*_MAX` defines in defs.rs),
//! so an update rewrites its field in place and no area moves. The manufacturing date is
//! `YYYY-MM-DD HH:MM` (UTC), 1996-01-01 00:01 to 9999-12-31 23:59. It lives in the VITA 46.11
//! Alternate Manufacturing Date/Time record, because the standard 3-byte field of the FRU board
//! area ends at 2027-11-24 20:15; the standard field stays 000000h (unspecified). The console
//! `FRU` menu reads and writes the same fields through the same path.
//!
//! # The format (protocol 2): one text, for a person and a payload CPU
//!
//! There is one mode. A person at a terminal reads it as it is; a payload CPU parses it with
//! three rules. The port is plain ASCII at 115200 baud, 8N1 (`IPMC_APP_UART_BAUD`).
//!
//! - The IPMC prints a start-up banner, one line, then the prompt `APP> ` (`PROMPT`, appdefs.rs
//!   `IPMC_APP_PROMPT`). It prints the prompt again after every answer.
//! - It echoes the request line: in half duplex the whole line when it ends, in full duplex each
//!   byte as it arrives (see "Half duplex and full duplex"). Backspace (08h or 7Fh) erases the last
//!   byte; in full duplex the erase shows at once, as BS SP BS.
//! - It takes a request line at CR, LF or CR LF (one line end; no empty second line). A line is at most `IPMC_APP_LINE_MAX` bytes. A line that is empty prints only the
//!   prompt again.
//! - Every request gets an answer: zero or more data lines, then exactly one final line.
//!   - A data line is `KEY: value`: KEY in capitals and underscores, one space after the colon,
//!     the value as the rest of the line (empty after the colon-space when there is none). A
//!     `FRU FIELDS` line for an empty field is `NAME:  (max n)`: the empty value leaves two
//!     blanks between the colon and the parenthesis. The `HELP` rows are the one exception: the
//!     aligned table, each row starting with two spaces.
//!   - The final line is `OK`, or `ERROR <CODE>: <sentence>` with CODE in capitals and
//!     underscores and the sentence written for a person. A sentence that quotes the request
//!     quotes at most `QUOTE_MAX` bytes of it and ends the quote in `...` when it cuts, so no
//!     final line outgrows the answer buffer whatever the length of the request.
//! - A request may start with a tag, `#` and 1 to 8 letters or digits. The final line carries it
//!   after the `OK` or `ERROR`: `OK #a7`, `ERROR #a7 TOO_LONG: ...`. Data lines carry no tag. A
//!   bad tag, or a line that was lost or could not be read (too long, a byte that is not
//!   printable ASCII, bytes lost or damaged on the port), is answered without a tag.
//! - Commands are not case sensitive.
//!
//! The banner is not an answer, so it has no final line:
//! `IPMC application port, <firmware name> v<version>, Tier <n>, protocol <n>. Type HELP or ?.`
//! A parser skips everything before its first request.
//!
//! ## The parsing rule for a payload CPU
//!
//! 1. Send the request line (CR LF at the end).
//! 2. Skip every line that starts with `APP> ` (the prompt, and the prompt joined with the echo
//!    of your own line).
//! 3. Collect the lines that look like `KEY: value`.
//! 4. The answer ends at the first line that is `OK`, starts with `OK ` or starts with `ERROR `
//!    (`final_line` is this rule in code). `OK` means the data lines are complete; `ERROR` means
//!    ignore them (the IPMC takes its data lines back when a command fails).
//!
//! 5. Wait for the prompt `APP> ` before you send the next request. In half duplex the IPMC
//!    listens again about one byte time (87 us at 115200 baud) after the blank of the prompt; a
//!    pause of 1 ms is ample.
//!
//! A payload matches an answer to its request by the tag.
//!
//! # Half duplex and full duplex
//!
//! `IPMC_APP_DUPLEX` (appdefs.rs) sets whether the port listens while it sends. The reasons for the
//! default are written beside it.
//!
//! | | `Duplex::Half` (default) | `Duplex::Full` |
//! |---|---|---|
//! | While the IPMC sends | the receiver is off; what arrives is ignored | it listens; what arrives waits in the 256-byte receive ring (`IPMC_APP_UART_RX_BUF`) |
//! | Echo | the whole line, when it ends | each byte, as it arrives |
//! | A request sent during an answer | is lost and gets no answer | runs after the answer, while the ring has room |
//! | RTS/CTS (`IPMC_APP_UART_FLOW`) | not available (refused at compile time) | available |
//!
//! A payload that follows the five rules works with both. The text on the wire is the same in both
//! modes, with two exceptions in half duplex: a line with a typed backspace is echoed corrected, and
//! a line that cannot run (too long, a bad byte, lost bytes) echoes only its line end.
//!
//! The receiver is switched by the UART driver, the same one the console uses. This crate only takes
//! the mode (`serve`) to know when it may echo: an echo is output, and output in the middle of a
//! request would make the port deaf to the rest of it.
//!
//! # Lost bytes
//!
//! The UART counts the bytes it loses (overrun, receive ring full). When the count moves, the
//! firmware discards every byte waiting in the receive ring and calls `LineEditor::damage`;
//! the next line end answers `ERROR LINE_DAMAGED: <n> bytes lost or damaged on the port; the line was
//! dropped` (no tag, because the tag may be among the lost bytes), nothing runs for it, and the
//! lines after it run normally. The firmware looks at the loss counter after every byte it takes,
//! before it serves that byte. A loss found then discards the byte in hand as well (it can be the
//! line end of the damaged line, or of a line before it, and it is not trusted) and ends the
//! pass; the editor stays damaged until a line end that arrives after the discard, so a suffix of
//! the damaged line never runs as a request of its own. Lines that were complete inside the
//! discarded bytes get no
//! answer at all: a payload CPU treats an answer that does not arrive within its timeout as a
//! lost request and sends it again. A payload that writes a field also compares the
//! `FRU SET` echo with what it sent. With `IPMC_APP_UART_FLOW` true the IPMC deasserts RTS only
//! when the data register holds an unread byte, so a sender that has a byte in flight can still
//! overrun by one byte; the overrun counter counts it and the line end is answered
//! `ERROR LINE_DAMAGED`.
//!
//! # A session
//!
//! `>` is not printed; the text below is what the terminal shows (typed text after `APP> `).
//!
//! ```text
//! IPMC application port, ipmc-nucleo-f401re v0.1.0, Tier 1, protocol 2. Type HELP or ?.
//! APP> STATUS
//! IPMB_ADDRESS: 82h
//! GA: 1
//! FRU_STATE: M4 FRU Active
//! PAYLOAD_POWER: on
//! HEALTH: ok
//! NVMRO: deasserted
//! UPTIME: 0d 00:17:48
//! OK
//! APP> #a7 FRU SET BOARD_SERIAL 1234567890123456789012345
//! ERROR #a7 TOO_LONG: BOARD_SERIAL is at most 24 characters
//! APP> FRU SET BOARD_SERIAL 00:11:22:33:44:55
//! BOARD_SERIAL: 00:11:22:33:44:55
//! OK
//! APP> IPMI 06 01
//! CC: 00h
//! DATA: 01 80 00 01 02 09 00 00 00 4B 49 00 00 00 00
//! COMMAND: App Get Device ID
//! OK
//! APP>
//! ```
//!
//! The commands are `HELP`, `?`, `INFO`, `STATUS`, `FRU STATE`, `FRU FIELDS`, `FRU GET`,
//! `FRU SET`, `FRU SAVE`, `IPMI` and `BOOTLOADER`. `HELP` prints the aligned list from the table (`COMMANDS`
//! in commands.rs), so the table is the one description of what the port accepts.
//!
//! # Where a byte goes
//!
//! ```text
//! UART byte -> serve -> LineEditor::push -> respond -> engine::run -> COMMANDS row -> handler -> AppHost
//!              (commands.rs)  (line.rs)     (commands.rs) (engine.rs)   (commands.rs)             (host.rs)
//! ```
//!
//! 1. The firmware reads bytes from the UART receive ring and gives each to `serve`. `serve`
//!    appends the echo (of the byte, or of the whole line when it ends) to the output buffer.
//! 2. The `LineEditor` returns `Fed::Line` when a line ends (and `Empty`, `TooLong`, `BadChar`
//!    or `Damaged` for a line that cannot run). `respond` passes a line to `engine::run` and
//!    gives the other states their `ERROR` line; every answer ends with the prompt.
//! 3. `run` strips the optional tag, finds the row of `COMMANDS` whose keywords the line starts
//!    with (the longest keyword sequence wins), splits the rest into the row's parameters and
//!    calls the handler.
//! 4. The handler asks the `AppHost` for whatever it needs and writes its data lines. It returns
//!    `Ok`, and `run` writes `OK`; or it returns a `Fail`, and `run` takes back the data lines
//!    and writes `ERROR <CODE>: <sentence>`.
//! 5. The firmware copies the output buffer to the UART transmit ring as the ring has room.
//!
//! The crate never touches hardware. Everything it needs from the board comes through the
//! `AppHost` trait (host.rs); the runtime implements the trait in `app_port.rs` over the IPMB
//! link layer, and the tests implement it over a `FruStore` (tests.rs).
//!
//! # Add your own command
//!
//! As an example, `UPTIME` answers `SECONDS: <n>`.
//!
//! 1. Write the handler in commands.rs. A handler has the signature of `Handler`: its
//!    arguments, the host, the output. It writes its data lines with `data` and returns `Ok`,
//!    or returns `Err(Fail::new("CODE", format_args!("sentence")))` before it has written
//!    anything it could not take back.
//!
//!    ```text
//!    /// cmd_uptime -- `UPTIME` answers `SECONDS: <n>`.
//!    fn cmd_uptime(_args: &Args<'_>, host: &mut dyn AppHost, out: &mut dyn Write) -> Result<(), Fail> {
//!        data(out, "SECONDS", format_args!("{}", host.status().uptime_s))
//!    }
//!    ```
//!
//! 2. Add one row to `COMMANDS` in commands.rs: the syntax string, one sentence of help and the
//!    handler. The syntax is the keywords in capitals (one or more words), then `[NAME]` for a
//!    required parameter, `{NAME}` for an optional one and `{NAME...}` for the rest of the line
//!    as one value (last). Optional parameters come last; two rows may not have the same
//!    keywords (the test `the_command_table_is_well_formed` rejects a bad row). A handler reads
//!    its parameters with `args.get(i)` (optional) or `args.required(i)?`, `i` counting from the
//!    first parameter after the keywords. `HELP` lists the row at once, aligned with the rest.
//!
//!    ```text
//!    Row { syntax: "UPTIME", help: "Seconds since reset", handler: cmd_uptime },
//!    ```
//!
//! 3. If the handler needs a value the host does not offer yet, add a method to `AppHost` in
//!    host.rs, implement it in the firmware (`LinkHost` in
//!    `crates/ipmc-runtime/src/app_port.rs`) and in the test host (`FakeHost` in
//!    tests.rs). The compiler lists the places that miss it.
//! 4. Add one row to `REQUEST_TABLE` in tests.rs: the request line and the answer the fake host
//!    must produce (`SECONDS: 1068` then `OK`). The test for the HELP table text (`HELP_TABLE`)
//!    gets the new row too. Run `cargo test -p ipmc-app`.
//! 5. Run `cargo clippy --workspace --all-targets -- -D warnings` and
//!    `python -I tools/dupcheck.py` (a handler that repeats another handler's code fails it).
//!
//! # Files
//!
//! - `host.rs`: `AppHost`, the board as the protocol sees it, and the plain types it passes.
//! - `line.rs`: `LineEditor` (bytes to lines, with echo) and `AnswerBuf` (a fixed text buffer).
//! - `engine.rs`: the command engine: `Row`, syntax strings, matching, `Args`, `Fail`, `HELP`,
//!   the final line, `run`.
//! - `commands.rs`: `COMMANDS`, the handlers, the banner, `respond` and `serve`.
#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
/// appdefs -- every setting of the application port, the file to edit first (src/appdefs.rs). The
/// module is mounted by `ipmc-defs`, because the UART driver and the bootloader read it as well.
pub use ipmc_defs::appdefs;

/// commands -- the command table, the handlers, the banner and the byte-to-answer step.
pub mod commands;
/// engine -- the command engine: syntax strings, matching, arguments, HELP, the final line.
pub mod engine;
/// host -- the `AppHost` trait and the types it passes.
pub mod host;
/// line -- the line editor and the answer buffer.
pub mod line;

#[cfg(test)]
mod tests;

pub use commands::{
    answer_final_line, banner, respond, serve, Served, ANSWER_MAX, COMMANDS, PROTOCOL_VERSION,
};
pub use engine::{
    check_table, final_line, run, Args, Fail, Handler, Row, END, PROMPT, QUOTE_MAX, TAG_MAX,
};
pub use host::{AppError, AppHost, IpmiData, SaveState, Status};
pub use line::{AnswerBuf, Echo, Edit, Fed, LineEditor};
