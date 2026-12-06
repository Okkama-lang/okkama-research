package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
)

func configuredPolicy(args []string, diagnostic io.Writer) (refundPolicy, error) {
	flags := flag.NewFlagSet("payment-go", flag.ContinueOnError)
	flags.SetOutput(diagnostic)
	name := flags.String("refund-policy", "allow-eligible", "allow-eligible or per-refund-limit")
	if err := flags.Parse(args); err != nil {
		return nil, err
	}
	if flags.NArg() != 0 {
		return nil, fmt.Errorf("unexpected positional argument %q", flags.Arg(0))
	}
	switch *name {
	case "allow-eligible":
		return allowEligible, nil
	case "per-refund-limit":
		return perRefundLimit(30), nil
	default:
		return nil, fmt.Errorf("unknown refund policy %q", *name)
	}
}

func main() {
	policy, err := configuredPolicy(os.Args[1:], os.Stderr)
	if errors.Is(err, flag.ErrHelp) {
		return
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	if err := run(os.Stdin, os.Stdout, policy); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
