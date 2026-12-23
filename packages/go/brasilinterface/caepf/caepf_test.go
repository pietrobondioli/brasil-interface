package caepf_test

import (
	"bytes"
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/caepf"
)

const (
	ruleLength = "caepf.R1"
	ruleOther  = "caepf.R2"
	sample     = "123.456.789/001-00"
)

// wantError checks that err is a library error of kind, raised by fn with rule (C-ERR-3). It never compares messages.
func wantError(t *testing.T, err error, kind brasilinterface.Kind, fn, rule string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != kind || e.Function != fn || e.Rule != rule {
		t.Fatalf("error = {%s %s %s}, want {%s %s %s}", e.Kind, e.Function, e.Rule, kind, fn, rule)
	}
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		sample, "111.444.777/001-54", "280.012.389/002-36", "000.000.000/006-16",
		"000.000.000/018-42", "123.456.789/999-78", " 123 456 789 001 00 ", "12345678900100",
		"00000000000616", // dv1 is 0 because its remainder is 10
	} {
		if !caepf.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "   ", "123.456.789/001-01", "00000000000617", "1234567890010", "123456789001000", "123456789001",
		"123_456_789_001_00", "１２３４５６７８９００１００", "1234567890010A",
	} {
		if caepf.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestIsValidOverLongIsFalse(t *testing.T) {
	t.Parallel()
	// 14 digits after the separators are dropped would pass, but the cap counts the raw input (C-NORM-8).
	long := "12345678900100" + string(bytes.Repeat([]byte(" "), 243))
	if caepf.IsValid(long) {
		t.Error("IsValid(over 256 code points) = true, want false")
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"12345678900100", sample},
		{" 123.456.789/001-00 ", sample},
		{"12345678900101", "123.456.789/001-01"}, // the check digits are not checked
	} {
		got, err := caepf.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{"123456789001", ruleLength},
		{"123456789001000", ruleLength},
		{"12345678900" + string(bytes.Repeat([]byte(" "), 246)) + "1", ruleLength},
		{"1234567890010A", ruleOther},
		{"123_456_789_001_00", ruleOther},
	} {
		_, err := caepf.Format(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "caepf.format", c.rule)
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{sample, "12345678900100"},
		{"12345678900101", "12345678900101"},
	} {
		got, err := caepf.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"1234567890010", ruleLength},
		{"123_456_789_001_00", ruleOther},
	} {
		_, err := caepf.Parse(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "caepf.parse", c.rule)
	}
}
