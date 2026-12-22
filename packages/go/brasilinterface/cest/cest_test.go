package cest_test

import (
	"errors"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/cest"
)

const (
	shaped  = "01.001.00"
	bare    = "0100100"
	ruleR1  = "cest.R1"
	ruleR3  = "cest.R3"
	fnFmt   = "cest.format"
	fnParse = "cest.parse"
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

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{bare, shaped}, {" 01 001 00 ", shaped}, {"99.999.99", "99.999.99"},
	} {
		got, err := cest.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	_, err := cest.Format("01.001.0")
	wantError(t, err, fnFmt, ruleR1)
	_, err = cest.Format("01.001.0A")
	wantError(t, err, fnFmt, ruleR1)
	_, err = cest.Format("01/001/00")
	wantError(t, err, fnFmt, ruleR3)
	_, err = cest.Format("")
	wantError(t, err, fnFmt, ruleR1)
	_, err = cest.Format("０１.００１.００")
	wantError(t, err, fnFmt, ruleR1)
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{shaped, bare}, {bare, bare}, {" 01 001 00 ", bare}, {"27.000.00", "2700000"},
	} {
		got, err := cest.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	_, err := cest.Parse("01.001.0")
	wantError(t, err, fnParse, ruleR1)
}
