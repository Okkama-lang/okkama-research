use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::io::{self, BufRead, Write};

#[derive(Deserialize)]
struct Request {
    step: String,
    #[serde(flatten)]
    command: Command,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case")]
enum Command {
    Authorize {
        payment: String,
        key: String,
        amount: i64,
        at: i64,
        approved: bool,
    },
    Capture {
        payment: String,
        key: String,
        amount: i64,
        at: i64,
    },
    Expire {
        payment: String,
        key: String,
        at: i64,
    },
    Summary {
        payment: String,
    },
    Summaries,
    Timeline {
        payment: String,
    },
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Change {
    Authorize { amount: i64, approved: bool },
    Capture(i64),
    Expire,
}

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum State {
    Authorized,
    Declined,
    Captured,
    Expired,
}

#[derive(Clone, Copy, Serialize)]
#[serde(rename_all = "snake_case")]
enum DomainError {
    AlreadyExists,
    UnknownPayment,
    KeyConflict,
    InvalidState,
    InvalidAmount,
    ExceedsRemaining,
    PartialNotSupported,
}

#[derive(Clone, Serialize)]
struct Event {
    key: String,
    kind: State,
    at: i64,
    amount: i64,
}

struct Payment {
    state: State,
    authorized: i64,
    captured: i64,
    events: Vec<Event>,
}

#[derive(Serialize)]
struct Summary<'a> {
    payment: &'a str,
    state: State,
    authorized: i64,
    captured: i64,
    refunded: i64,
}

impl Payment {
    fn summary<'a>(&self, id: &'a str) -> Summary<'a> {
        Summary {
            payment: id,
            state: self.state,
            authorized: self.authorized,
            captured: self.captured,
            refunded: 0,
        }
    }
}

#[derive(Clone, Copy)]
struct WriteResult {
    state: State,
    amount: Option<i64>,
}

type WriteResponse = Result<WriteResult, DomainError>;
type RecordedWrite = (Change, i64, WriteResponse);

#[derive(Default)]
struct Ledger {
    payments: BTreeMap<String, Payment>,
    replay: HashMap<(String, String), RecordedWrite>,
}

impl Ledger {
    fn apply(&mut self, id: &str, key: &str, at: i64, change: Change) -> WriteResponse {
        let (p, amount, recorded) = match change {
            Change::Authorize { amount, approved } => {
                if self.payments.contains_key(id) {
                    return Err(DomainError::AlreadyExists);
                }
                if amount <= 0 {
                    return Err(DomainError::InvalidAmount);
                }
                let state = if approved {
                    State::Authorized
                } else {
                    State::Declined
                };
                let p = self
                    .payments
                    .entry(id.to_owned())
                    .or_insert_with(|| Payment {
                        state,
                        authorized: if approved { amount } else { 0 },
                        captured: 0,
                        events: Vec::new(),
                    });
                (p, amount, None)
            }
            Change::Capture(amount) => {
                let p = self
                    .payments
                    .get_mut(id)
                    .ok_or(DomainError::UnknownPayment)?;
                if p.state != State::Authorized {
                    return Err(DomainError::InvalidState);
                }
                if amount <= 0 {
                    return Err(DomainError::InvalidAmount);
                }
                use std::cmp::Ordering::*;
                match amount.cmp(&p.authorized) {
                    Less => return Err(DomainError::PartialNotSupported),
                    Greater => return Err(DomainError::ExceedsRemaining),
                    Equal => {}
                }
                p.captured = amount;
                p.state = State::Captured;
                (p, amount, Some(amount))
            }
            Change::Expire => {
                let p = self
                    .payments
                    .get_mut(id)
                    .ok_or(DomainError::UnknownPayment)?;
                if p.state != State::Authorized {
                    return Err(DomainError::InvalidState);
                }
                p.state = State::Expired;
                (p, 0, None)
            }
        };
        p.events.push(Event {
            key: key.to_owned(),
            kind: p.state,
            at,
            amount,
        });
        debug_assert!(0 <= p.captured && p.captured <= p.authorized);
        Ok(WriteResult {
            state: p.state,
            amount: recorded,
        })
    }

    fn write(&mut self, payment: &str, key: String, at: i64, change: Change) -> WriteResponse {
        let id = (payment.to_owned(), key);
        if let Some((original, original_at, outcome)) = self.replay.get(&id) {
            if *original == change && *original_at == at {
                return *outcome;
            }
            return Err(DomainError::KeyConflict);
        }
        let outcome = self.apply(payment, &id.1, at, change);
        self.replay.insert(id, (change, at, outcome));
        outcome
    }

    fn handle(&mut self, command: Command) -> Answer<'_> {
        match command {
            Command::Summary { payment } => self.payments.get_key_value(&payment).map_or_else(
                || Answer::error(DomainError::UnknownPayment),
                |(id, p)| Answer::Summary {
                    summary: p.summary(id),
                },
            ),
            Command::Summaries => Answer::Summaries {
                summaries: self.payments.iter().map(|(id, p)| p.summary(id)).collect(),
            },
            Command::Timeline { payment } => self.payments.get(&payment).map_or_else(
                || Answer::error(DomainError::UnknownPayment),
                |p| {
                    let mut timeline: Vec<_> = p.events.iter().collect();
                    timeline.sort_unstable_by(|a, b| (a.at, &a.key).cmp(&(b.at, &b.key)));
                    Answer::Timeline { timeline }
                },
            ),
            Command::Authorize {
                payment,
                key,
                amount,
                at,
                approved,
            } => {
                let result = self.write(&payment, key, at, Change::Authorize { amount, approved });
                Answer::from_write(payment, result)
            }
            Command::Capture {
                payment,
                key,
                amount,
                at,
            } => {
                let result = self.write(&payment, key, at, Change::Capture(amount));
                Answer::from_write(payment, result)
            }
            Command::Expire { payment, key, at } => {
                let result = self.write(&payment, key, at, Change::Expire);
                Answer::from_write(payment, result)
            }
        }
    }
}

#[derive(Serialize)]
#[serde(untagged)]
enum Answer<'a> {
    Write {
        payment: String,
        result: State,
        #[serde(skip_serializing_if = "Option::is_none")]
        amount: Option<i64>,
    },
    Error {
        error: DomainError,
    },
    Summary {
        summary: Summary<'a>,
    },
    Summaries {
        summaries: Vec<Summary<'a>>,
    },
    Timeline {
        timeline: Vec<&'a Event>,
    },
}

impl Answer<'_> {
    fn error(error: DomainError) -> Self {
        Self::Error { error }
    }
    fn from_write(payment: String, response: WriteResponse) -> Self {
        match response {
            Ok(x) => Self::Write {
                payment,
                result: x.state,
                amount: x.amount,
            },
            Err(error) => Self::error(error),
        }
    }
}

#[derive(Serialize)]
struct Response<'a> {
    step: String,
    #[serde(flatten)]
    answer: Answer<'a>,
}

// Envelope validation for malformed inputs belongs to the common harness.
fn run(input: impl BufRead, mut output: impl Write) -> Result<(), Box<dyn std::error::Error>> {
    let mut ledger = Ledger::default();
    for (i, line) in input.lines().enumerate() {
        let Request { step, command } = serde_json::from_str(&line?).map_err(|error| {
            io::Error::new(
                io::ErrorKind::InvalidData,
                format!("line {}: {error}", i + 1),
            )
        })?;
        serde_json::to_writer(
            &mut output,
            &Response {
                step,
                answer: ledger.handle(command),
            },
        )?;
        writeln!(output)?;
    }
    output.flush()?;
    Ok(())
}

fn main() {
    if let Err(error) = run(io::stdin().lock(), io::BufWriter::new(io::stdout().lock())) {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
