package cep_test

import (
	"bytes"
	"errors"
	"regexp"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cep"
)

const (
	ruleLength = "cep.R1"
	ruleOther  = "cep.R2"
	ruleLetter = "cep.R3"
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
	for _, v := range []string{"01311-000", "01311000", " 01310-100 ", "01310 100", "01310.100", "00000000"} {
		if !cep.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "   ", "1310100", "013101000", "01310-10a", "０１３１０１００", "01310/100", "01310-100\x00",
	} {
		if cep.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestIsValidOverLongIsFalse(t *testing.T) {
	t.Parallel()
	// 256 code points after the separators are dropped would pass, but the cap counts the raw input (C-NORM-8).
	long := "01310100" + string(bytes.Repeat([]byte(" "), 249))
	if cep.IsValid(long) {
		t.Error("IsValid(over 256 code points) = true, want false")
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"01310100", "01310-100"},
		{" 01310-100 ", "01310-100"},
		{"01311.000", "01311-000"},
	} {
		got, err := cep.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	// Each error names the rule the value breaks: length (R1), a character that is not allowed (R2), a letter or a
	// non-ASCII digit (R3). The cap is R1 too.
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{"   ", ruleLength},
		{"1310100", ruleLength},
		{"013101000", ruleLength},
		{"01310" + string(bytes.Repeat([]byte(" "), 252)) + "100", ruleLength},
		{"01310/100", ruleOther},
		{"01310-10a", ruleLetter},
		{"０１３１０１００", ruleLetter},
	} {
		_, err := cep.Format(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "cep.format", c.rule)
	}
}

func TestGenerate(t *testing.T) {
	t.Parallel()
	canonical := regexp.MustCompile(`^\d{8}$`)
	formatted := regexp.MustCompile(`^\d{5}-\d{3}$`)
	for range 200 {
		if v := cep.Generate(); !canonical.MatchString(v) || !cep.IsValid(v) {
			t.Fatalf("Generate() = %q, want 8 digits that are valid", v)
		}
		if v := cep.Generate(cep.WithFormatted(true)); !formatted.MatchString(v) || !cep.IsValid(v) {
			t.Fatalf("Generate(formatted) = %q, want 00000-000 that is valid", v)
		}
	}
}

// TestGenerateScripted fixes the draws: the digits 0 to 7 give 01234567, and a byte at or above the largest
// multiple of 10 below 256 is redrawn.
func TestGenerateScripted(t *testing.T) {
	t.Parallel()
	if got := cep.GenerateFrom(bytes.NewReader([]byte{0, 1, 2, 3, 4, 5, 6, 7})); got != "01234567" {
		t.Fatalf("GenerateFrom = %q, want 01234567", got)
	}
	if got := cep.GenerateFrom(bytes.NewReader([]byte{255, 0, 1, 2, 3, 4, 5, 6, 7})); got != "01234567" {
		t.Fatalf("GenerateFrom with a redraw = %q, want 01234567", got)
	}
	got := cep.GenerateFrom(bytes.NewReader([]byte{0, 1, 2, 3, 4, 5, 6, 7}), cep.WithFormatted(true))
	if got != "01234-567" {
		t.Fatalf("GenerateFrom formatted = %q, want 01234-567", got)
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"01310100", "01310100"},
		{"\t01310-100\n", "01310100"},
		{"01311.000", "01311000"},
	} {
		got, err := cep.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	_, err := cep.Parse("1310100")
	wantError(t, err, brasilinterface.KindInvalidInput, "cep.parse", ruleLength)
	_, err = cep.Parse("01310-10a")
	wantError(t, err, brasilinterface.KindInvalidInput, "cep.parse", ruleLetter)
}

func TestGetState(t *testing.T) {
	t.Parallel()
	got, err := cep.GetState("01310-100")
	if err != nil || got.Uf != "SP" {
		t.Fatalf("GetState(01310-100) = %+v, %v; want SP", got, err)
	}
	_, err = cep.GetState("1310100")
	wantError(t, err, brasilinterface.KindInvalidInput, "cep.getState", ruleLength)
	_, err = cep.GetState("00999999")
	wantError(t, err, brasilinterface.KindOutOfRange, "cep.getState", "cep.R21")
	// 01000000 to 01000999 has no UF (cep.R20).
	_, err = cep.GetState("01000500")
	wantError(t, err, brasilinterface.KindUnsupported, "cep.getState", "cep.R20")
}
