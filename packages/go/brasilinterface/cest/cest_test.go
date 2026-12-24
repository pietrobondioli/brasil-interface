package cest_test

import (
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cest"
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
	wantError(t, err, fnFmt, ruleR3)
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

func TestIsValidAndGet(t *testing.T) {
	t.Parallel()
	if !cest.IsValid("03.010.00") || cest.IsValid("01.110.00") {
		t.Error("IsValid: want true for 03.010.00 and false for 01.110.00")
	}
	info, ok := cest.Get("01.001.00")
	if !ok || info.Cest != bare || info.Segment != "Autopeças" || len(info.Items) != 1 {
		t.Fatalf("Get(01.001.00) = %+v, %v", info, ok)
	}
	if item := info.Items[0]; item.Annex != "II" || item.Item != "1.0" {
		t.Errorf("Get(01.001.00) item = %s %s, want II 1.0", item.Annex, item.Item)
	}
	if _, ok := cest.Get("01.110.00"); ok {
		t.Error("Get(01.110.00) found a row, want none")
	}
}

func TestInvalidUTF8IsCestR1(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"\xff", "0100\xc3", "0100100\xff"} {
		_, err := cest.Parse(v)
		wantError(t, err, fnParse, ruleR1)
		_, err = cest.Format(v)
		wantError(t, err, fnFmt, ruleR1)
		if cest.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
		if _, ok := cest.Get(v); ok {
			t.Errorf("Get(%q) found a record", v)
		}
	}
}
