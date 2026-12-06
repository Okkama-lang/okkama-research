mod policy;

use policy::{ConfiguredPolicy, RefundPolicy};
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
    Refund {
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
    Refund(i64),
    Expire,
}

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum State {
    Authorized,
    Declined,
    PartiallyCaptured,
    Captured,
    Expired,
    PartiallyRefunded,
    Refunded,
}

// A posting describes this accepted action, not the aggregate status.
// In particular, a partial capture or refund cannot post a partial event kind.
#[derive(Clone, Copy, Serialize)]
#[serde(rename_all = "snake_case")]
enum Posting {
    Authorized,
    Declined,
    Captured,
    Expired,
    Refunded,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum DomainError {
    AlreadyExists,
    UnknownPayment,
    KeyConflict,
    InvalidState,
    InvalidAmount,
    ExceedsRemaining,
    PolicyDenied,
}

#[derive(Clone, Serialize)]
struct Event {
    key: String,
    kind: Posting,
    at: i64,
    amount: i64,
}

struct Payment {
    state: State,
    authorized: i64,
    captured: i64,
    refunded: i64,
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
    fn check_capture(&self, amount: i64) -> Result<(), DomainError> {
        if !matches!(self.state, State::Authorized | State::PartiallyCaptured) {
            return Err(DomainError::InvalidState);
        }
        check_amount(amount, self.authorized - self.captured)
    }

    fn check_refund(&self, amount: i64) -> Result<(), DomainError> {
        if !matches!(self.state, State::Captured | State::PartiallyRefunded) {
            return Err(DomainError::InvalidState);
        }
        check_amount(amount, self.captured - self.refunded)
    }

    fn summary<'a>(&self, id: &'a str) -> Summary<'a> {
        Summary {
            payment: id,
            state: self.state,
            authorized: self.authorized,
            captured: self.captured,
            refunded: self.refunded,
        }
    }
}

fn check_amount(amount: i64, remaining: i64) -> Result<(), DomainError> {
    if amount <= 0 {
        return Err(DomainError::InvalidAmount);
    }
    if amount > remaining {
        return Err(DomainError::ExceedsRemaining);
    }
    Ok(())
}

#[derive(Clone, Copy)]
struct WriteResult {
    posting: Posting,
    amount: Option<i64>,
}

type WriteResponse = Result<WriteResult, DomainError>;
type RecordedWrite = (Change, i64, WriteResponse);

struct Ledger<P> {
    payments: BTreeMap<String, Payment>,
    replay: HashMap<(String, String), RecordedWrite>,
    policy: P,
}

impl<P: RefundPolicy> Ledger<P> {
    fn new(policy: P) -> Self {
        Self {
            payments: BTreeMap::new(),
            replay: HashMap::new(),
            policy,
        }
    }

    fn apply(&mut self, id: &str, key: &str, at: i64, change: Change) -> WriteResponse {
        let (p, posting, amount, recorded) = match change {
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
                        refunded: 0,
                        events: Vec::new(),
                    });
                let posting = if approved {
                    Posting::Authorized
                } else {
                    Posting::Declined
                };
                (p, posting, amount, None)
            }
            Change::Capture(amount) => {
                let p = self
                    .payments
                    .get_mut(id)
                    .ok_or(DomainError::UnknownPayment)?;
                p.check_capture(amount)?;
                p.captured += amount;
                p.state = if p.captured == p.authorized {
                    State::Captured
                } else {
                    State::PartiallyCaptured
                };
                (p, Posting::Captured, amount, Some(amount))
            }
            Change::Refund(amount) => {
                let p = self
                    .payments
                    .get_mut(id)
                    .ok_or(DomainError::UnknownPayment)?;
                p.check_refund(amount)?;
                if !self.policy.allows(amount) {
                    return Err(DomainError::PolicyDenied);
                }
                p.refunded += amount;
                p.state = if p.refunded == p.captured {
                    State::Refunded
                } else {
                    State::PartiallyRefunded
                };
                (p, Posting::Refunded, amount, Some(amount))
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
                (p, Posting::Expired, 0, None)
            }
        };
        p.events.push(Event {
            key: key.to_owned(),
            kind: posting,
            at,
            amount,
        });
        debug_assert!(0 <= p.refunded && p.refunded <= p.captured && p.captured <= p.authorized);
        Ok(WriteResult {
            posting,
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
            Command::Refund {
                payment,
                key,
                amount,
                at,
            } => {
                let result = self.write(&payment, key, at, Change::Refund(amount));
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
        result: Posting,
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
                result: x.posting,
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
fn run(
    input: impl BufRead,
    mut output: impl Write,
    policy: impl RefundPolicy,
) -> Result<(), Box<dyn std::error::Error>> {
    let mut ledger = Ledger::new(policy);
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
    let policy = ConfiguredPolicy::select(std::env::args().skip(1)).unwrap_or_else(|error| {
        eprintln!("{error}");
        std::process::exit(2);
    });
    if let Err(error) = run(
        io::stdin().lock(),
        io::BufWriter::new(io::stdout().lock()),
        policy,
    ) {
        eprintln!("{error}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    struct Spy<'a> {
        chosen: ConfiguredPolicy,
        calls: &'a RefCell<Vec<i64>>,
    }

    impl RefundPolicy for Spy<'_> {
        fn allows(&self, amount: i64) -> bool {
            self.calls.borrow_mut().push(amount);
            self.chosen.allows(amount)
        }
    }

    #[test]
    fn only_fresh_eligible_refunds_reach_policy() {
        for (args, allow31, want_refund, posts) in [
            (vec![], true, 61, 4),
            (vec!["--refund-policy", "allow-eligible"], true, 61, 4),
            (vec!["--refund-policy", "per-refund-limit"], false, 30, 3),
        ] {
            let chosen = ConfiguredPolicy::select(args.into_iter().map(str::to_owned)).unwrap();
            assert!(chosen.allows(30));
            assert_eq!(chosen.allows(31), allow31);
            let calls = RefCell::new(Vec::new());
            let mut l = Ledger::new(Spy {
                chosen,
                calls: &calls,
            });
            let mut write = |key: &str, at: i64, change| l.write("p", key.to_owned(), at, change);
            let check_error = |result: WriteResponse, want| assert_eq!(result.err(), Some(want));
            check_error(
                write("unknown", 1, Change::Refund(30)),
                DomainError::UnknownPayment,
            );
            assert!(
                write(
                    "a",
                    1,
                    Change::Authorize {
                        amount: 100,
                        approved: true
                    }
                )
                .is_ok()
            );
            check_error(
                write("early", 2, Change::Refund(30)),
                DomainError::InvalidState,
            );
            assert!(write("c", 2, Change::Capture(100)).is_ok());
            check_error(
                write("unknown", 1, Change::Refund(30)),
                DomainError::UnknownPayment,
            );
            check_error(
                write("early", 2, Change::Refund(30)),
                DomainError::InvalidState,
            );
            check_error(
                write("excess", 3, Change::Refund(101)),
                DomainError::ExceedsRemaining,
            );
            check_error(
                write("zero", 3, Change::Refund(0)),
                DomainError::InvalidAmount,
            );
            for _ in 0..2 {
                let result = write("r31", 4, Change::Refund(31));
                if allow31 {
                    assert_eq!(result.unwrap().amount, Some(31));
                } else {
                    check_error(result, DomainError::PolicyDenied);
                }
            }
            assert_eq!(
                write("edge", 4, Change::Refund(30)).unwrap().amount,
                Some(30)
            );
            check_error(
                write("edge", 5, Change::Refund(30)),
                DomainError::KeyConflict,
            );
            check_error(
                write("edge", 4, Change::Refund(29)),
                DomainError::KeyConflict,
            );
            assert_eq!(
                write("edge", 4, Change::Refund(30)).unwrap().amount,
                Some(30)
            );
            assert_eq!(*calls.borrow(), [31, 30]);
            let p = &l.payments["p"];
            assert_eq!(p.refunded, want_refund);
            assert_eq!(p.events.len(), posts);
            assert!(matches!(p.state, State::PartiallyRefunded));
        }
    }

    #[test]
    fn invalid_configuration_does_not_fall_back() {
        let args = ["--refund-policy", "unknown"].map(str::to_owned);
        assert!(ConfiguredPolicy::select(args).is_err());
    }
}
