package currency_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/currency"
)

// TestAssignedValueChangesNothing assigns to currency.FourteenCatorze, as any program can. The library reads
// the name the value was built with, so both values keep their meaning.
func TestAssignedValueChangesNothing(t *testing.T) {
	t.Setenv("BRASIL_INTERFACE_SERIAL", "1") // the package variable is shared, so this test is not parallel
	catorze := currency.FourteenCatorze
	t.Cleanup(func() { currency.FourteenCatorze = catorze })
	currency.FourteenCatorze = currency.FourteenQuatorze
	if got, err := currency.ConvertToWords("14", currency.WithFourteen(catorze)); err != nil || got != "catorze reais" {
		t.Errorf("catorze = %q, %v", got, err)
	}
	if got, err := currency.ConvertToWords("14"); err != nil || got != "quatorze reais" {
		t.Errorf("default = %q, %v", got, err)
	}
}

const (
	rule20    = "currency.R20"
	canonical = "1234.56"
)

func TestParseReturnsTheCanonicalAmount(t *testing.T) {
	t.Parallel()
	cases := map[string]string{
		"R$ 1.234,56":             canonical,
		"1.234,56":                canonical,
		"1234,56":                 canonical,
		"0,50":                    "0.50",
		"000,01":                  "0.01",
		"0.100,00":                "100.00",
		"12.345.678,90":           "12345678.90",
		"  R$ 1,00 \t":            "1.00",
		"R$ 1.234.567.890.123,45": "1234567890123.45",
	}
	for value, want := range cases {
		got, err := currency.Parse(value)
		if err != nil || got != want {
			t.Errorf("Parse(%q) = %q, %v; want %q", value, got, err, want)
		}
	}
}

func TestParseNamesTheRuleOfTheShape(t *testing.T) {
	t.Parallel()
	rules := map[string]string{
		canonical:  rule20,
		"R$1,00":   rule20,
		"1":        rule20,
		"1.23,45":  "currency.R21",
		"-1,00":    "currency.R23",
		"R$ -1,00": "currency.R23",
		"1\xff":    rule20,
	}
	for value, rule := range rules {
		_, err := currency.Parse(value)
		var e *brasilinterface.Error
		if !errors.As(err, &e) || e.Kind != brasilinterface.KindInvalidInput || e.Rule != rule {
			t.Errorf("Parse(%q): got %v, want invalid_input %s", value, err, rule)
		}
	}
	if _, err := currency.Parse(strings.Repeat("1", 257)); err == nil {
		t.Error("257 code points: want an error")
	}
}
