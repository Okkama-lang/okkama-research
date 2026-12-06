package main

// By the time the ledger calls this function, the amount is positive and
// within the remaining captured total, and the refund is in an eligible state.
// The policy sees only the amount and neither changes nor persists state.
type refundPolicy func(amount int64) bool

func allowEligible(_ int64) bool { return true }

func perRefundLimit(limit int64) refundPolicy {
	return func(amount int64) bool { return amount <= limit }
}
