package ncm_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/ncm"
)

const (
	item       = "0101.21.00"
	notInTable = "0101.21.01"
)

// wantError checks that err is an invalid_input library error raised by fn with rule (C-ERR-3). It never compares
// messages.
func wantError(t *testing.T, err error, fn, rule string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != brasilinterface.KindInvalidInput || e.Function != fn || e.Rule != rule {
		t.Fatalf("error = {%s %s %s}, want {invalid_input %s %s}", e.Kind, e.Function, e.Rule, fn, rule)
	}
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{item, "01012100", "0101 21 00", "0101 .21.00", " 9706.90.00 "} {
		if !ncm.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"0101.2", "0101.21", "0102.29.1", notInTable, "0101.21.00 Ex 01", "0101.21.0A", "", "   ",
		strings.Repeat("0", 257),
	} {
		if ncm.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"01012100", item},
		{notInTable, notInTable},
		{" 0101 21 00 ", item},
	} {
		got, err := ncm.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{item, "01012100"},
		{" 0101 21 00 ", "01012100"},
		{notInTable, "01012101"},
	} {
		got, err := ncm.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
}

func TestFormatAndParseRejectTheWrongShape(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"0101.21", "0101-21.00", "", strings.Repeat("0", 257)} {
		_, err := ncm.Format(v)
		wantError(t, err, "ncm.format", "ncm.R1")
		_, err = ncm.Parse(v)
		wantError(t, err, "ncm.parse", "ncm.R1")
	}
}

func TestDotOutOfPlaceIsR3(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"01.01.21.00", "0101.2100"} {
		if ncm.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false (R3)", v)
		}
		_, err := ncm.Format(v)
		wantError(t, err, "ncm.format", "ncm.R3")
		_, err = ncm.Parse(v)
		wantError(t, err, "ncm.parse", "ncm.R3")
	}
}
