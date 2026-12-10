package main

import (
	"encoding/json"
	"slices"
)

const horizon = 10000

type Day int
type Interval struct {
	Start Day `json:"start_day"`
	End   Day `json:"end_day"`
}
type Price struct {
	Version   string `json:"version"`
	Effective Day    `json:"effective_day"`
	Unit      int64  `json:"unit_price"`
}
type Plan struct {
	Name     string  `json:"plan"`
	Versions []Price `json:"versions"`
}
type Config struct {
	Revision string `json:"revision"`
	Retry    string `json:"retry_policy"`
	Catalog  []Plan `json:"catalog"`
}
type InvoiceID struct {
	SubscriptionID string `json:"subscription_id"`
	Start          Day    `json:"cycle_start_day"`
}
type Subscription struct {
	ID            string    `json:"subscription_id"`
	State         string    `json:"state"`
	Plan          string    `json:"plan"`
	CancelPending bool      `json:"cancel_pending"`
	TrialEnd      *Day      `json:"trial_end_day"`
	Cycle         *Interval `json:"cycle"`
	ServiceEnd    *Day      `json:"service_end_day_exclusive"`
	EndReason     *string   `json:"end_reason"`
}

func (s Subscription) boundary() (Day, bool) {
	switch s.State {
	case "trial":
		return *s.TrialEnd, true
	case "active":
		return s.Cycle.End, true
	default:
		return 0, false
	}
}

type Accrual struct {
	Start   Day    `json:"start_day"`
	Plan    string `json:"plan"`
	Version string `json:"version"`
	Unit    int64  `json:"unit_price"`
}
type Line struct {
	Accrual
	End       Day   `json:"end_day"`
	Numerator int64 `json:"numerator"`
}
type CollectionAttempt struct {
	Ordinal  int    `json:"ordinal"`
	Day      Day    `json:"day"`
	Decision string `json:"decision"`
	NextDue  *Day   `json:"next_due_day"`
}
type Invoice struct {
	ID            InvoiceID           `json:"invoice_id"`
	Issued        Day                 `json:"issued_day"`
	Cycle         Interval            `json:"cycle"`
	PricingPolicy string              `json:"pricing_policy"`
	Lines         []Line              `json:"lines"`
	Amount        int64               `json:"amount"`
	State         string              `json:"state"`
	NextDue       *Day                `json:"next_due_day"`
	Attempts      []CollectionAttempt `json:"attempts"`
}
type Command struct {
	Step           string    `json:"step"`
	Op             string    `json:"op"`
	Client         string    `json:"client_id"`
	Key            string    `json:"key"`
	SubscriptionID string    `json:"subscription_id"`
	Plan           string    `json:"plan"`
	Trial          bool      `json:"trial"`
	Day            Day       `json:"day"`
	InvoiceID      InvoiceID `json:"invoice_id"`
	Decision       string    `json:"decision"`
}

type Event map[string]any
type Receipt struct {
	Step   string          `json:"step"`
	Op     string          `json:"op"`
	Result json.RawMessage `json:"result,omitempty"`
	Error  string          `json:"error,omitempty"`
	Events []Event         `json:"events"`
}
type RequestID struct{ client, key string }
type Remembered struct {
	command Command
	receipt Receipt
}
type account struct {
	snapshot      Subscription
	scheduledPlan string // Empty means no accepted deferred switch.
	accrual       []Accrual
	switched      *Day
	invoices      []InvoiceID
}
type RetryPolicy func(ordinal int, actual Day) (Day, bool)

type Engine struct {
	day          Day
	revision     string
	catalog      map[string][]Price
	accounts     map[string]*account
	invoices     map[InvoiceID]Invoice
	receipts     map[RequestID]Remembered
	afterFailure RetryPolicy
}

func ptr[T any](value T) *T { return &value }

func NewEngine(c Config) *Engine {
	catalog := make(map[string][]Price, len(c.Catalog))
	for _, p := range c.Catalog {
		catalog[p.Name] = slices.Clone(p.Versions)
	}
	var retry RetryPolicy
	switch c.Retry {
	case "retry2":
		retry = func(ordinal int, actual Day) (Day, bool) { return actual + 1, ordinal == 1 }
	case "retry3":
		retry = func(ordinal int, actual Day) (Day, bool) { return actual + Day(ordinal), ordinal <= 2 }
	}
	return &Engine{revision: c.Revision, catalog: catalog, accounts: make(map[string]*account),
		invoices: make(map[InvoiceID]Invoice), receipts: make(map[RequestID]Remembered), afterFailure: retry}
}

func (e *Engine) priceAt(plan string, day Day) (Price, string) {
	versions, known := e.catalog[plan]
	if !known {
		return Price{}, "unknown_plan"
	}
	for i := len(versions) - 1; i >= 0; i-- {
		if versions[i].Effective <= day {
			return versions[i], ""
		}
	}
	return Price{}, "plan_not_yet_available"
}

func event(kind string, day Day, fields Event) Event {
	fields["kind"], fields["day"] = kind, day
	return fields
}
func accrual(day Day, plan string, p Price) Accrual {
	return Accrual{Start: day, Plan: plan, Version: p.Version, Unit: p.Unit}
}
func (e *Engine) open(a *account, day Day, p Price) Event {
	s := &a.snapshot
	s.State, s.TrialEnd, s.Cycle = "active", nil, &Interval{day, day + 30}
	a.accrual = []Accrual{accrual(day, s.Plan, p)}
	return event("cycle_opened", day, Event{"subscription_id": s.ID, "plan": s.Plan, "version": p.Version, "unit_price": p.Unit, "cycle": *s.Cycle})
}
func (e *Engine) end(a *account, day Day, reason string) Event {
	s := &a.snapshot
	s.State, s.CancelPending, s.TrialEnd, s.Cycle = "ended", false, nil, nil
	s.ServiceEnd, s.EndReason = ptr(day), ptr(reason)
	a.scheduledPlan = ""
	return event("service_ended", day, Event{"subscription_id": s.ID, "reason": reason})
}
func (e *Engine) issue(a *account, day Day) Event {
	cycle := *a.snapshot.Cycle
	id := InvoiceID{a.snapshot.ID, cycle.Start}
	lines := make([]Line, 0, len(a.accrual))
	var numerator int64
	for i, rate := range a.accrual {
		end := day
		if i+1 < len(a.accrual) {
			end = a.accrual[i+1].Start
		}
		segment := rate.Unit * int64(end-rate.Start)
		numerator += segment
		lines = append(lines, Line{rate, end, segment})
	}
	amount := (numerator + 15) / 30
	e.invoices[id] = Invoice{ID: id, Issued: day, Cycle: cycle, PricingPolicy: "invoice_half_up_30_v1",
		Lines: lines, Amount: amount, State: "collectible", NextDue: ptr(day), Attempts: []CollectionAttempt{}}
	a.invoices = append(a.invoices, id)
	return event("invoice_issued", day, Event{"invoice_id": id, "amount": amount})
}
func (e *Engine) advance(target Day) ([]Event, string) {
	if target < e.day {
		return nil, "time_regression"
	}
	events := []Event{}
	for {
		var due *account
		var first Day
		for _, a := range e.accounts {
			day, ok := a.snapshot.boundary()
			if ok && day <= target && (due == nil || (day < first || (day == first && a.snapshot.ID < due.snapshot.ID))) {
				due, first = a, day
			}
		}
		if due == nil {
			break
		}
		if due.snapshot.State == "active" {
			events = append(events, e.issue(due, first))
		}
		switch {
		case due.snapshot.CancelPending:
			events = append(events, e.end(due, first, "cancelled"))
		case first+30 > horizon:
			events = append(events, e.end(due, first, "horizon"))
		default:
			if due.scheduledPlan != "" {
				due.snapshot.Plan, due.scheduledPlan = due.scheduledPlan, ""
			}
			p, err := e.priceAt(due.snapshot.Plan, first)
			if err != "" {
				panic("active plan unavailable at renewal")
			}
			events = append(events, e.open(due, first, p))
		}
	}
	e.day = target
	return events, ""
}
func (e *Engine) start(c Command) (any, []Event, string) {
	if _, ok := e.accounts[c.SubscriptionID]; ok {
		return nil, nil, "duplicate_subscription"
	}
	p, err := e.priceAt(c.Plan, e.day)
	if err != "" {
		return nil, nil, err
	}
	days := Day(30)
	if c.Trial {
		days += 5
	}
	if e.day+days > horizon {
		return nil, nil, "horizon_exceeded"
	}
	a := &account{snapshot: Subscription{ID: c.SubscriptionID, Plan: c.Plan}}
	var emitted Event
	if c.Trial {
		trialEnd := e.day + 5
		a.snapshot.State, a.snapshot.TrialEnd = "trial", ptr(trialEnd)
		emitted = event("trial_started", e.day, Event{"subscription_id": c.SubscriptionID, "plan": c.Plan, "trial_end_day": trialEnd})
	} else {
		emitted = e.open(a, e.day, p)
	}
	e.accounts[c.SubscriptionID] = a
	return a.snapshot, []Event{emitted}, ""
}
func (e *Engine) cancelChange(a *account, cancel bool) (any, []Event, string) {
	s := &a.snapshot
	if s.State == "ended" {
		return nil, nil, "invalid_subscription_state"
	}
	if cancel == s.CancelPending {
		if cancel {
			return nil, nil, "already_pending"
		}
		return nil, nil, "nothing_pending"
	}
	s.CancelPending = cancel
	kind := "cancellation_cleared"
	payload := Event{"subscription_id": s.ID}
	if cancel {
		kind = "cancellation_scheduled"
		payload["effective_day"], _ = s.boundary()
	}
	return *s, []Event{event(kind, e.day, payload)}, ""
}
func (e *Engine) changePlan(a *account, plan string) (any, []Event, string) {
	s := &a.snapshot
	if s.State != "active" {
		return nil, nil, "invalid_subscription_state"
	}
	opening := s.Cycle.Start == e.day
	if e.revision == "b0" && !opening {
		return nil, nil, "invalid_change_day"
	}
	if a.switched != nil && *a.switched == e.day {
		return nil, nil, "already_switched_today"
	}
	p, err := e.priceAt(plan, e.day)
	if err != "" {
		return nil, nil, err
	}
	if s.Plan == plan {
		return nil, nil, "same_plan"
	}
	prior := s.Plan
	s.Plan = plan
	if opening {
		a.accrual = a.accrual[:0]
	}
	a.accrual = append(a.accrual, accrual(e.day, plan, p))
	a.switched = ptr(e.day)
	return *s, []Event{event("plan_switched", e.day, Event{"subscription_id": s.ID, "prior_plan": prior, "plan": plan, "version": p.Version, "unit_price": p.Unit})}, ""
}
func (e *Engine) scheduleSwitch(a *account, plan string) (any, []Event, string) {
	s := &a.snapshot
	if s.State != "active" {
		return nil, nil, "invalid_subscription_state"
	}
	if a.scheduledPlan != "" {
		return nil, nil, "already_scheduled"
	}
	if _, err := e.priceAt(plan, e.day); err != "" {
		return nil, nil, err
	}
	if s.Plan == plan {
		return nil, nil, "same_plan"
	}
	a.scheduledPlan = plan
	return *s, []Event{event("plan_switch_scheduled", e.day, Event{
		"subscription_id": s.ID, "plan": plan, "effective_day": s.Cycle.End,
	})}, ""
}
func (e *Engine) attempt(c Command) (any, []Event, string) {
	inv, ok := e.invoices[c.InvoiceID]
	if !ok {
		return nil, nil, "unknown_invoice"
	}
	if inv.State != "collectible" {
		return nil, nil, "terminal_invoice"
	}
	if e.day < *inv.NextDue {
		return nil, nil, "not_due"
	}
	if n := len(inv.Attempts); n > 0 && inv.Attempts[n-1].Day == e.day {
		return nil, nil, "already_attempted_today"
	}
	result := CollectionAttempt{Ordinal: len(inv.Attempts) + 1, Day: e.day, Decision: c.Decision}
	if c.Decision == "success" {
		inv.State = "paid"
	} else {
		inv.State = "exhausted"
		if e.afterFailure != nil {
			due, scheduled := e.afterFailure(result.Ordinal, e.day)
			if scheduled && e.day < due && due <= horizon {
				inv.State = "collectible"
				result.NextDue = ptr(due)
			}
		}
	}
	inv.NextDue = result.NextDue
	inv.Attempts = append(inv.Attempts, result)
	e.invoices[c.InvoiceID] = inv
	return inv, []Event{event("collection_attempted", e.day, Event{"invoice_id": c.InvoiceID, "attempt": result, "state": inv.State})}, ""
}
func (e *Engine) dispatch(c Command) (any, []Event, string) {
	switch c.Op {
	case "advance":
		emitted, err := e.advance(c.Day)
		return map[string]Day{"day": c.Day}, emitted, err
	case "start":
		return e.start(c)
	case "attempt":
		return e.attempt(c)
	case "read_invoice":
		inv, ok := e.invoices[c.InvoiceID]
		if !ok {
			return nil, nil, "not_found"
		}
		return inv, nil, ""
	}
	a, ok := e.accounts[c.SubscriptionID]
	if !ok {
		if readOnly(c.Op) {
			return nil, nil, "not_found"
		}
		return nil, nil, "unknown_subscription"
	}
	switch c.Op {
	case "read_subscription":
		return a.snapshot, nil, ""
	case "list_invoices":
		invoices := make([]Invoice, 0, len(a.invoices))
		for _, ref := range a.invoices {
			invoices = append(invoices, e.invoices[ref])
		}
		return invoices, nil, ""
	case "cancel":
		return e.cancelChange(a, true)
	case "reactivate":
		return e.cancelChange(a, false)
	case "switch":
		return e.changePlan(a, c.Plan)
	case "schedule_switch":
		return e.scheduleSwitch(a, c.Plan)
	}
	panic("unvalidated command")
}
func readOnly(op string) bool {
	return op == "read_subscription" || op == "read_invoice" || op == "list_invoices"
}

func (e *Engine) Apply(c Command) Receipt {
	id := RequestID{c.Client, c.Key}
	fingerprint := c
	fingerprint.Step = ""
	if !readOnly(c.Op) {
		if old, ok := e.receipts[id]; ok {
			if old.command != fingerprint {
				return Receipt{Step: c.Step, Op: c.Op, Error: "key_conflict", Events: []Event{}}
			}
			replay := old.receipt
			replay.Step = c.Step
			return replay
		}
	}
	result, emitted, domainErr := e.dispatch(c)
	if emitted == nil {
		emitted = []Event{}
	}
	receipt := Receipt{Step: c.Step, Op: c.Op, Error: domainErr, Events: emitted}
	if domainErr == "" {
		raw, err := json.Marshal(result)
		if err != nil {
			panic(err)
		} // All result structures are deliberately JSON-representable.
		receipt.Result = raw
	}
	if !readOnly(c.Op) {
		e.receipts[id] = Remembered{fingerprint, receipt}
	}
	return receipt
}
