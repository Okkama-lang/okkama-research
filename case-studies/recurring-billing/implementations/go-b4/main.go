package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"regexp"
	"strings"
	"unicode/utf8"
)

var identifier = regexp.MustCompile("^[a-z0-9_-]{1,64}$")

// JSON parsing enforces the shared trace contract before dispatching any command.
func parse(data []byte) (any, error) {
	if !utf8.Valid(data) {
		return nil, fmt.Errorf("invalid UTF-8")
	}
	decoder := json.NewDecoder(bytes.NewReader(data))
	decoder.UseNumber()
	value, err := parseValue(decoder)
	if err != nil {
		return nil, err
	}
	if _, err = decoder.Token(); err != io.EOF {
		return nil, fmt.Errorf("trailing input")
	}
	return value, nil
}

func parseValue(d *json.Decoder) (any, error) {
	token, err := d.Token()
	if err != nil {
		return nil, err
	}
	switch t := token.(type) {
	case json.Number:
		if strings.ContainsAny(string(t), ".eE") {
			return nil, fmt.Errorf("expected integer")
		}
		return t, nil
	case json.Delim:
		switch t {
		case '{':
			object := map[string]any{}
			for d.More() {
				raw, err := d.Token()
				if err != nil {
					return nil, err
				}
				key, ok := raw.(string)
				if !ok {
					return nil, fmt.Errorf("expected field")
				}
				if _, ok = object[key]; ok {
					return nil, fmt.Errorf("duplicate field %q", key)
				}
				value, err := parseValue(d)
				if err != nil {
					return nil, err
				}
				object[key] = value
			}
			_, err = d.Token()
			return object, err
		case '[':
			array := []any{}
			for d.More() {
				value, err := parseValue(d)
				if err != nil {
					return nil, err
				}
				array = append(array, value)
			}
			_, err = d.Token()
			return array, err
		default:
			return nil, fmt.Errorf("unexpected delimiter")
		}
	default:
		return token, nil
	}
}
func fields(raw any, keys ...string) (map[string]any, error) {
	object, ok := raw.(map[string]any)
	if !ok || len(object) != len(keys) {
		return nil, fmt.Errorf("expected fields: %s", strings.Join(keys, ", "))
	}
	for _, key := range keys {
		if _, ok = object[key]; !ok {
			return nil, fmt.Errorf("missing field %q", key)
		}
	}
	return object, nil
}
func text(value any) string { s, _ := value.(string); return s }
func integer(value any, low, high int64) (int64, error) {
	n, ok := value.(json.Number)
	if !ok {
		return 0, fmt.Errorf("expected integer")
	}
	i, err := n.Int64()
	if err != nil || i < low || i > high {
		return 0, fmt.Errorf("integer out of bounds")
	}
	return i, nil
}

func readConfig(data []byte) (Config, error) {
	raw, err := parse(data)
	if err != nil {
		return Config{}, err
	}
	f, err := fields(raw, "revision", "retry_policy", "catalog")
	if err != nil {
		return Config{}, err
	}
	c := Config{Revision: text(f["revision"]), Retry: text(f["retry_policy"])}
	switch c.Revision {
	case "b0", "b1":
		if c.Retry != "single" {
			return Config{}, fmt.Errorf("expected single retry policy")
		}
	case "b2", "b3", "b4":
		if c.Retry != "retry2" && c.Retry != "retry3" {
			return Config{}, fmt.Errorf("expected retry2 or retry3")
		}
	default:
		return Config{}, fmt.Errorf("unknown revision")
	}
	entries, ok := f["catalog"].([]any)
	if !ok || len(entries) == 0 {
		return Config{}, fmt.Errorf("expected nonempty catalog")
	}
	previous := ""
	for _, entry := range entries {
		m, err := fields(entry, "plan", "versions")
		if err != nil {
			return Config{}, err
		}
		name := text(m["plan"])
		if !identifier.MatchString(name) || name <= previous {
			return Config{}, fmt.Errorf("invalid catalog plan order")
		}
		previous = name
		versions, ok := m["versions"].([]any)
		if !ok || len(versions) == 0 {
			return Config{}, fmt.Errorf("expected nonempty versions")
		}
		p := Plan{Name: name}
		seen := map[string]bool{}
		previousDay := int64(-1)
		for _, version := range versions {
			v, err := fields(version, "version", "effective_day", "unit_price")
			if err != nil {
				return Config{}, err
			}
			label := text(v["version"])
			day, err := integer(v["effective_day"], 0, horizon)
			if err != nil {
				return Config{}, err
			}
			if seen[label] || !identifier.MatchString(label) || day <= previousDay {
				return Config{}, fmt.Errorf("invalid catalog version order")
			}
			seen[label], previousDay = true, day
			amount, err := integer(v["unit_price"], 1, 1000000000)
			if err != nil {
				return Config{}, err
			}
			p.Versions = append(p.Versions, Price{label, Day(day), amount})
		}
		if c.Revision != "b3" && c.Revision != "b4" && (len(versions) != 1 || previousDay != 0) {
			return Config{}, fmt.Errorf("expected one day-zero version")
		}
		c.Catalog = append(c.Catalog, p)
	}
	return c, nil
}

var arguments = map[string][]string{
	"advance": {"day"}, "start": {"subscription_id", "plan", "trial"},
	"cancel": {"subscription_id"}, "reactivate": {"subscription_id"}, "switch": {"subscription_id", "plan"},
	"schedule_switch":   {"subscription_id", "plan"},
	"attempt":           {"invoice_id", "decision"},
	"read_subscription": {"subscription_id"}, "read_invoice": {"invoice_id"}, "list_invoices": {"subscription_id"},
}

func readCommand(data []byte, revision string) (Command, error) {
	raw, err := parse(data)
	if err != nil {
		return Command{}, err
	}
	m, ok := raw.(map[string]any)
	if !ok {
		return Command{}, fmt.Errorf("expected command object")
	}
	op := text(m["op"])
	if op == "schedule_switch" && revision != "b4" {
		return Command{}, fmt.Errorf("schedule_switch requires b4")
	}
	args, ok := arguments[op]
	if !ok {
		return Command{}, fmt.Errorf("unknown command")
	}
	keys := []string{"step", "op"}
	if !readOnly(op) {
		keys = append(keys, "client_id", "key")
	}
	if _, err := fields(m, append(keys, args...)...); err != nil {
		return Command{}, err
	}
	for _, key := range []string{"step", "client_id", "key", "subscription_id", "plan"} {
		if value, present := m[key]; present && !identifier.MatchString(text(value)) {
			return Command{}, fmt.Errorf("invalid identifier %q", key)
		}
	}
	if op == "start" {
		if _, ok := m["trial"].(bool); !ok {
			return Command{}, fmt.Errorf("expected trial Boolean")
		}
	}
	if op == "attempt" && text(m["decision"]) != "success" && text(m["decision"]) != "failure" {
		return Command{}, fmt.Errorf("invalid attempt outcome")
	}
	if op == "advance" {
		if _, err := integer(m["day"], 0, horizon); err != nil {
			return Command{}, err
		}
	}
	if ref, present := m["invoice_id"]; present {
		f, err := fields(ref, "subscription_id", "cycle_start_day")
		if err != nil {
			return Command{}, err
		}
		if !identifier.MatchString(text(f["subscription_id"])) {
			return Command{}, fmt.Errorf("invalid invoice subscription ID")
		}
		if _, err := integer(f["cycle_start_day"], 0, horizon); err != nil {
			return Command{}, err
		}
	}
	var c Command
	err = json.Unmarshal(data, &c)
	return c, err
}
func run(args []string, in io.Reader, out io.Writer) error {
	if len(args) != 1 {
		return fmt.Errorf("usage: billing CONFIG.json < commands.jsonl")
	}
	data, err := os.ReadFile(args[0])
	if err != nil {
		return err
	}
	config, err := readConfig(data)
	if err != nil {
		return err
	}
	reader := bufio.NewReader(in)
	var commands []Command
	seen := map[string]bool{}
	for {
		line, err := reader.ReadBytes('\n')
		if len(line) > 0 {
			c, parseErr := readCommand(line, config.Revision)
			if parseErr != nil {
				return parseErr
			}
			if seen[c.Step] {
				return fmt.Errorf("duplicate step %q", c.Step)
			}
			commands = append(commands, c)
			seen[c.Step] = true
		}
		if err == io.EOF {
			break
		}
		if err != nil {
			return err
		}
	}
	engine := NewEngine(config)
	encoder := json.NewEncoder(out)
	for _, c := range commands {
		if err := encoder.Encode(engine.Apply(c)); err != nil {
			return err
		}
	}
	return nil
}
func main() {
	if err := run(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "invalid billing trace:", err)
		os.Exit(2)
	}
}
