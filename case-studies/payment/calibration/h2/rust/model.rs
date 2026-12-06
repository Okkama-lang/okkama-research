#[derive(PartialEq, Eq)]
enum Phase {
    Authorized,
    Captured,
}

#[derive(Debug)]
pub enum CaptureError {
    InvalidState,
    InvalidAmount,
    ExceedsRemaining,
    PartialNotSupported,
}

pub struct Payment {
    phase: Phase,
    authorized: i64,
    captured: i64,
    events: i64,
}

pub struct Summary {
    phase: &'static str,
    amount: i64,
    events: i64,
}

impl Payment {
    pub fn authorized() -> Self {
        Self {
            phase: Phase::Authorized,
            authorized: 100,
            captured: 0,
            events: 1,
        }
    }

    pub fn capture(&self, amount: i64) -> Result<Self, CaptureError> {
        if self.phase != Phase::Authorized {
            return Err(CaptureError::InvalidState);
        }
        if amount <= 0 {
            return Err(CaptureError::InvalidAmount);
        }
        if amount > self.authorized {
            return Err(CaptureError::ExceedsRemaining);
        }
        if amount != self.authorized {
            return Err(CaptureError::PartialNotSupported);
        }
        Ok(Self {
            phase: Phase::Captured,
            authorized: self.authorized,
            captured: amount,
            events: self.events + 1,
        })
    }

    pub fn summary(&self) -> Summary {
        Summary {
            phase: match self.phase {
                Phase::Authorized => "authorized",
                Phase::Captured => "captured",
            },
            amount: self.captured,
            events: self.events,
        }
    }
}

pub fn observe(label: &str, value: &Payment) {
    let Summary {
        phase,
        amount,
        events,
    } = value.summary();
    assert_eq!(amount, if phase == "captured" { 100 } else { 0 });
    println!("{label} {phase} events={events}");
}
