package main

import "testing"

func TestPolicyInvokedOnlyOnFreshEligibleFailure(t *testing.T) {
	e := NewEngine(Config{Revision: "b3", Retry: "retry3", Catalog: []Plan{{"basic", []Price{{"v1", 0, 100}}}}})
	var calls []Day
	retry := e.afterFailure
	e.afterFailure = func(ordinal int, day Day) (Day, bool) { calls = append(calls, day); return retry(ordinal, day) }
	step := 0
	apply := func(c Command, wantErr string) Receipt {
		step++
		c.Step = string(rune('a' + step))
		c.Client = "client"
		if c.Key == "" {
			c.Key = c.Step
		}
		receipt := e.Apply(c)
		if receipt.Error != wantErr {
			t.Fatalf("%+v: error %q, want %q", c, receipt.Error, wantErr)
		}
		return receipt
	}
	apply(Command{Op: "start", SubscriptionID: "sub", Plan: "basic"}, "")
	apply(Command{Op: "advance", Day: 30}, "")
	a := Command{Op: "attempt", Key: "retry", InvoiceID: InvoiceID{"sub", 0}, Decision: "failure"}
	first := apply(a, "")
	apply(Command{Op: "attempt", InvoiceID: a.InvoiceID, Decision: "failure"}, "not_due")
	apply(Command{Op: "advance", Day: 31}, "")
	apply(Command{Op: "attempt", InvoiceID: a.InvoiceID, Decision: "success"}, "")
	replay := apply(a, "")
	apply(Command{Op: "attempt", InvoiceID: a.InvoiceID, Decision: "failure"}, "terminal_invoice")
	if string(first.Result) != string(replay.Result) {
		t.Fatal("cached receipt changed after later successful collection")
	}
	if len(calls) != 1 || calls[0] != 30 {
		t.Fatalf("unexpected policy invocations: %v", calls)
	}
}
