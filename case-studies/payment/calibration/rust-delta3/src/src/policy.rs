/// The ledger calls this only for fresh, eligible, positive refunds within
/// the captured remaining balance. The policy cannot see ledger state.
pub(crate) trait RefundPolicy {
    fn allows(&self, amount: i64) -> bool;
}

#[derive(Clone, Copy)]
pub(crate) enum ConfiguredPolicy {
    AllowEligible,
    PerRefundLimit { limit: i64 },
}

impl ConfiguredPolicy {
    pub(crate) fn select(args: impl IntoIterator<Item = String>) -> Result<Self, String> {
        let args: Vec<_> = args.into_iter().collect();
        match args.as_slice() {
            [] => Ok(Self::AllowEligible),
            [flag, name] if flag == "--refund-policy" => match name.as_str() {
                "allow-eligible" => Ok(Self::AllowEligible),
                "per-refund-limit" => Ok(Self::PerRefundLimit { limit: 30 }),
                _ => Err(format!("unknown refund policy: {name}")),
            },
            _ => {
                Err("usage: payment-pilot [--refund-policy allow-eligible|per-refund-limit]".into())
            }
        }
    }
}

impl RefundPolicy for ConfiguredPolicy {
    fn allows(&self, amount: i64) -> bool {
        match self {
            Self::AllowEligible => true,
            Self::PerRefundLimit { limit } => amount <= *limit,
        }
    }
}
