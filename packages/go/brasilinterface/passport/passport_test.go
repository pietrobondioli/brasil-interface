package passport_test

import (
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/passport"
)

func TestIsValidAcceptsTwoLettersAndSixDigits(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"CS265436", "FH123456", "fh123456", "FH 123456", "OO000000"} {
		if !passport.IsValid(v) {
			t.Errorf("IsValid(%q) = false", v)
		}
	}
	invalid := []string{"", "FH12345", "FH1234567", "F1234567", "1H123456", "FH12345A", "AB-123456", "ÉH123456"}
	for _, v := range invalid {
		if passport.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestFormatAndParseGiveTheCanonicalForm(t *testing.T) {
	t.Parallel()
	if got, err := passport.Format("fh 123456"); err != nil || got != "FH123456" {
		t.Errorf("Format = %q, %v", got, err)
	}
	if got, err := passport.Parse(" AB 123456 "); err != nil || got != "AB123456" {
		t.Errorf("Parse = %q, %v", got, err)
	}
}

func TestWrongShapeIsInvalidInputNamingTheRule(t *testing.T) {
	t.Parallel()
	const (
		shapeRule   = "passport.R1"
		lettersRule = "passport.R2"
	)
	cases := map[string]string{
		"FH12345":   shapeRule,
		"AB-123456": shapeRule,
		"A-123456":  lettersRule,
		"F\n123456": lettersRule,
		"-H123456":  lettersRule,
		"1H123456":  lettersRule,
		"F1234567":  lettersRule,
		"ÉH123456":  lettersRule,
	}
	for v, want := range cases {
		_, err := passport.Format(v)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidInput || lib.Rule != want {
			t.Errorf("Format(%q) = %v, want invalid_input %s", v, err, want)
		}
	}
	if _, err := passport.Parse("1H123456"); !errors.Is(err, brasilinterface.ErrInvalidInput) {
		t.Errorf("Parse(1H123456) = %v, want invalid_input", err)
	}
}

func TestGenerateIsAlwaysValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		if v := passport.Generate(); len(v) != 8 || !passport.IsValid(v) {
			t.Fatalf("Generate = %q, not a valid passport number", v)
		}
	}
}
