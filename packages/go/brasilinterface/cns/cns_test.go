package cns_test

import (
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cns"
)

func TestIsValidChecksTheDefinitiveAndProvisionalNumbers(t *testing.T) {
	t.Parallel()
	valid := []string{"123456789010000", "200055910360003", "100000000060018", "700000000000005", "123 456 789 010 000"}
	for _, v := range valid {
		if !cns.IsValid(v) {
			t.Errorf("IsValid(%q) = false", v)
		}
	}
	invalid := []string{
		"123456789010001", "100000000060010", "700000000000006", "000000000000000",
		"300000000000000", "12345", "123.456.789-010000", "",
	}
	for _, v := range invalid {
		if cns.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestFormatAndParseGiveTheDigitsWithNoCheck(t *testing.T) {
	t.Parallel()
	if got, err := cns.Format("123 456 789 010 000"); err != nil || got != "123456789010000" {
		t.Errorf("Format = %q, %v", got, err)
	}
	if got, err := cns.Parse("  700000000000006  "); err != nil || got != "700000000000006" {
		t.Errorf("Parse = %q, %v", got, err)
	}
}

func TestWrongShapeNamesTheRule(t *testing.T) {
	t.Parallel()
	cases := map[string]string{"12345": "cns.R1", "123.456.789-010000": "cns.R2"}
	for v, want := range cases {
		_, err := cns.Format(v)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidInput || lib.Rule != want {
			t.Errorf("Format(%q) = %v, want invalid_input %s", v, err, want)
		}
	}
}
