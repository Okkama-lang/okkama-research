package main

import (
	"io"
	"slices"
	"testing"
)

func TestConfiguredPolicyThresholdAndDefault(t *testing.T) {
	for _, tc := range []struct {
		name   string
		want31 bool
	}{
		{"", true},
		{"allow-eligible", true},
		{"per-refund-limit", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			var args []string
			if tc.name != "" {
				args = []string{"--refund-policy", tc.name}
			}
			policy, err := configuredPolicy(args, io.Discard)
			if err != nil {
				t.Fatal(err)
			}
			if !policy(30) || policy(31) != tc.want31 {
				t.Fatal("configured threshold differs")
			}
		})
	}
	if _, err := configuredPolicy([]string{"--refund-policy", "unknown"}, io.Discard); err == nil {
		t.Fatal("invalid configuration must not start another policy")
	}
}

func TestPolicyRunsOnlyForFreshEligibleRefunds(t *testing.T) {
	for _, tc := range []struct {
		name         string
		limit        bool
		wantRefunded int64
	}{
		{"allow", false, 61},
		{"limit", true, 30},
	} {
		t.Run(tc.name, func(t *testing.T) {
			chosen := refundPolicy(allowEligible)
			if tc.limit {
				chosen = perRefundLimit(30)
			}
			var calls []int64
			l := newLedger(func(amount int64) bool {
				calls = append(calls, amount)
				return chosen(amount)
			})
			base := write{Payment: "p", At: 1}
			authorize := base
			authorize.Op, authorize.Key, authorize.Amount, authorize.Approved = "authorize", "a", 100, true
			capture := base
			capture.Op, capture.Key, capture.Amount = "capture", "c", 100
			refund := func(key string, amount int64) write {
				x := base
				x.Op, x.Key, x.Amount = "refund", key, amount
				return x
			}
			submit := func(input write, wantResult, wantError string) {
				t.Helper()
				got, err := l.handle(input)
				if err != nil || got.Result != wantResult || got.Error != wantError {
					t.Fatalf("%+v => %+v, %v; want result=%q error=%q", input, got, err, wantResult, wantError)
				}
			}
			submit(refund("unknown", 30), "", "unknown_payment")
			submit(authorize, "authorized", "")
			submit(refund("early", 30), "", "invalid_state")
			submit(capture, "captured", "")
			submit(refund("unknown", 30), "", "unknown_payment") // Cached failure after eligibility changed.
			submit(refund("early", 30), "", "invalid_state")
			submit(refund("over", 101), "", "exceeds_remaining")
			submit(refund("zero", 0), "", "invalid_amount")
			if tc.limit {
				submit(refund("deny", 31), "", "policy_denied")
				submit(refund("deny", 31), "", "policy_denied")
			} else {
				submit(refund("deny", 31), "refunded", "")
				submit(refund("deny", 31), "refunded", "")
			}
			submit(refund("edge", 30), "refunded", "")
			changed := refund("edge", 30)
			changed.At++
			submit(changed, "", "key_conflict")
			submit(refund("edge", 30), "refunded", "")
			submit(refund("edge", 29), "", "key_conflict")
			if !slices.Equal(calls, []int64{31, 30}) {
				t.Fatalf("policy called for %v, want [31 30]", calls)
			}
			p := l.payments["p"]
			wantPosts := 4
			if tc.limit {
				wantPosts = 3
			}
			if p.refunded != tc.wantRefunded || p.state != "partially_refunded" || len(p.history) != wantPosts {
				t.Fatalf("unexpected final state %+v", p)
			}
		})
	}
}
