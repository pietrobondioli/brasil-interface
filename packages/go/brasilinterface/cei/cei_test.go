package cei_test

import (
	"bytes"
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cei"
)

const (
	ruleLength = "cei.R1"
	ruleOther  = "cei.R2"
	sample     = "21.234.56789/16"
	badLetter  = "2123456789A6"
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
		"212345678916", sample, " 21 234 567 891 6 ", "110000000014", "512345678907", "100000000030",
	} {
		if !cei.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "   ", "212345678917", "21234567891", "2123456789160", badLetter, "21,234,567,891,6",
	} {
		if cei.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestIsValidOverLongIsFalse(t *testing.T) {
	t.Parallel()
	// 12 digits after the separators are dropped would pass, but the cap counts the raw input (C-NORM-8).
	long := "212345678916" + string(bytes.Repeat([]byte(" "), 245))
	if cei.IsValid(long) {
		t.Error("IsValid(over 256 code points) = true, want false")
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"212345678916", sample},
		{" 21 234 567 891 6 ", sample},
		{"212345678917", "21.234.56789/17"}, // the check digit is not checked
	} {
		got, err := cei.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{"21234567891", ruleLength},
		{"2123456789160", ruleLength},
		{"21" + string(bytes.Repeat([]byte(" "), 252)) + "34567891", ruleLength},
		{badLetter, ruleOther},
		{"21,234,567,891,6", ruleOther},
	} {
		_, err := cei.Format(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "cei.format", c.rule)
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{sample, "212345678916"},
		{"212345678917", "212345678917"},
	} {
		got, err := cei.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"2123456789160", ruleLength},
		{badLetter, ruleOther},
	} {
		_, err := cei.Parse(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "cei.parse", c.rule)
	}
}
