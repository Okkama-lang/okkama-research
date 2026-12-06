package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"sort"
)

type write struct {
	Op       string
	Payment  string
	Key      string
	Amount   int64
	At       int64
	Approved bool
}

type command struct {
	Step string
	write
}

type event struct {
	Key    string `json:"key"`
	Kind   string `json:"kind"`
	At     int64  `json:"at"`
	Amount int64  `json:"amount"`
}

type payment struct {
	state                          string
	authorized, captured, refunded int64
	history                        []event
}

type summary struct {
	Payment    string `json:"payment"`
	State      string `json:"state"`
	Authorized int64  `json:"authorized"`
	Captured   int64  `json:"captured"`
	Refunded   int64  `json:"refunded"`
}

func (p payment) view(id string) summary {
	return summary{Payment: id, State: p.state, Authorized: p.authorized, Captured: p.captured, Refunded: p.refunded}
}

type outcome struct {
	Payment   string     `json:"payment,omitempty"`
	Result    string     `json:"result,omitempty"`
	Amount    int64      `json:"amount,omitempty"`
	Error     string     `json:"error,omitempty"`
	Summary   *summary   `json:"summary,omitempty"`
	Summaries *[]summary `json:"summaries,omitempty"`
	Timeline  *[]event   `json:"timeline,omitempty"`
}

type replayKey struct{ payment, key string }
type replay struct {
	request  write
	response outcome
}

type ledger struct {
	payments      map[string]payment
	replays       map[replayKey]replay
	refundAllowed refundPolicy
}

func newLedger(refundAllowed refundPolicy) ledger {
	return ledger{
		payments:      make(map[string]payment),
		replays:       make(map[replayKey]replay),
		refundAllowed: refundAllowed,
	}
}

func fail(code string) outcome { return outcome{Error: code} }

func (l *ledger) apply(w write) outcome {
	p, exists := l.payments[w.Payment]
	result := outcome{Payment: w.Payment}
	switch w.Op {
	case "authorize":
		if exists {
			return fail("already_exists")
		}
		if w.Amount <= 0 {
			return fail("invalid_amount")
		}
		p.state = "declined"
		if w.Approved {
			p.state = "authorized"
			p.authorized = w.Amount
		}
	case "capture", "expire", "refund":
		if !exists {
			return fail("unknown_payment")
		}
		switch w.Op {
		case "expire":
			if p.state != "authorized" {
				return fail("invalid_state")
			}
			p.state = "expired"
		case "capture":
			if p.state != "authorized" && p.state != "partially_captured" {
				return fail("invalid_state")
			}
			if w.Amount <= 0 {
				return fail("invalid_amount")
			}
			if w.Amount > p.authorized-p.captured {
				return fail("exceeds_remaining")
			}
			p.captured += w.Amount
			p.state = "partially_captured"
			if p.captured == p.authorized {
				p.state = "captured"
			}
			result.Result = "captured"
			result.Amount = w.Amount
		case "refund":
			if p.state != "captured" && p.state != "partially_refunded" {
				return fail("invalid_state")
			}
			if w.Amount <= 0 {
				return fail("invalid_amount")
			}
			if w.Amount > p.captured-p.refunded {
				return fail("exceeds_remaining")
			}
			if !l.refundAllowed(w.Amount) {
				return fail("policy_denied")
			}
			p.refunded += w.Amount
			p.state = "partially_refunded"
			if p.refunded == p.captured {
				p.state = "refunded"
			}
			result.Result = "refunded"
			result.Amount = w.Amount
		}
	}
	if result.Result == "" {
		result.Result = p.state
	}
	p.history = append(p.history, event{w.Key, result.Result, w.At, w.Amount})
	l.payments[w.Payment] = p
	return result
}

func (l *ledger) replayWrite(w write) outcome {
	k := replayKey{w.Payment, w.Key}
	if old, exists := l.replays[k]; exists {
		if old.request != w {
			return fail("key_conflict")
		}
		return old.response
	}
	r := l.apply(w)
	l.replays[k] = replay{w, r}
	return r
}

func (l *ledger) handle(w write) (outcome, error) {
	switch w.Op {
	case "authorize", "capture", "expire", "refund":
		return l.replayWrite(w), nil
	case "summaries":
		list := make([]summary, 0, len(l.payments))
		for id, p := range l.payments {
			list = append(list, p.view(id))
		}
		sort.Slice(list, func(i, j int) bool { return list[i].Payment < list[j].Payment })
		return outcome{Summaries: &list}, nil
	case "summary", "timeline":
		p, ok := l.payments[w.Payment]
		if !ok {
			return fail("unknown_payment"), nil
		}
		if w.Op == "summary" {
			v := p.view(w.Payment)
			return outcome{Summary: &v}, nil
		}
		events := append([]event{}, p.history...)
		sort.Slice(events, func(i, j int) bool {
			if events[i].At != events[j].At {
				return events[i].At < events[j].At
			}
			return events[i].Key < events[j].Key
		})
		return outcome{Timeline: &events}, nil
	default:
		return outcome{}, fmt.Errorf("unknown operation %q", w.Op)
	}
}

// The shared fixture harness validates request envelopes before invoking the adapter.
func run(input io.Reader, output io.Writer, refundAllowed refundPolicy) error {
	l := newLedger(refundAllowed)
	rows := bufio.NewScanner(input)
	rows.Buffer(make([]byte, 0, 4096), 1024*1024)
	enc := json.NewEncoder(output)
	for n := 1; rows.Scan(); n++ {
		var c command
		if err := json.Unmarshal(rows.Bytes(), &c); err != nil {
			return fmt.Errorf("line %d: %w", n, err)
		}
		r, err := l.handle(c.write)
		if err != nil {
			return fmt.Errorf("line %d: %w", n, err)
		}
		envelope := struct {
			Step string `json:"step"`
			outcome
		}{c.Step, r}
		if err := enc.Encode(envelope); err != nil {
			return err
		}
	}
	return rows.Err()
}
