package main

import "testing"

func TestDelta1PartialRefundAndReplay(t *testing.T) {
	l := ledger{make(map[string]payment), make(map[replayKey]replay)}
	send := func(op, key string, amount int64) outcome {
		t.Helper()
		r, err := l.handle(write{Op: op, Payment: "p", Key: key, Amount: amount, Approved: op == "authorize"})
		if err != nil {
			t.Fatal(err)
		}
		return r
	}
	send("authorize", "a", 100)
	send("capture", "c", 30)
	if got := send("refund", "too-soon", 10); got.Error != "invalid_state" {
		t.Fatalf("refund before full capture = %+v", got)
	}
	send("capture", "complete", 70)
	if got := send("refund", "too-soon", 10); got.Error != "invalid_state" {
		t.Fatalf("failed replay = %+v", got)
	}
	if got := send("refund", "r", 40); got.Result != "refunded" || got.Amount != 40 {
		t.Fatalf("partial refund = %+v", got)
	}
	if got := send("refund", "r", 41); got.Error != "key_conflict" {
		t.Fatalf("changed retry = %+v", got)
	}
	if got := send("refund", "over", 61); got.Error != "exceeds_remaining" {
		t.Fatalf("over-refund = %+v", got)
	}
	p := l.payments["p"]
	if p.state != "partially_refunded" || p.refunded != 40 || len(p.history) != 4 {
		t.Fatalf("partial state = %+v", p)
	}
	send("refund", "final", 60)
	if got := send("refund", "r", 40); got.Result != "refunded" || got.Amount != 40 {
		t.Fatalf("retry after closing refund = %+v", got)
	}
	p = l.payments["p"]
	if p.state != "refunded" || p.refunded != 100 || len(p.history) != 5 {
		t.Fatalf("final state = %+v", p)
	}
}
