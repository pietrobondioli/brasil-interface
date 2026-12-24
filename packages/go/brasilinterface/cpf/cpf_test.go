package cpf_test

import (
	"bytes"
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cpf"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"724.245.617-70", " 72424561770 ", "590.238.147-97"} {
		if !cpf.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{"", "72424561771", "00000000000", "7242456172X", "５２９９８２２４７２５"} {
		if cpf.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	got, err := cpf.Format("72424561770")
	if err != nil || got != "724.245.617-70" {
		t.Fatalf("Format = %q, %v", got, err)
	}
	got, err = cpf.Format("72424561770", cpf.WithObfuscate(true))
	if err != nil || got != "***.245.617-**" {
		t.Fatalf("Format obfuscated = %q, %v", got, err)
	}
	if _, err := cpf.Format("123"); !errors.Is(err, brasilinterface.ErrInvalidInput) {
		t.Fatalf("Format(short) error = %v, want invalid_input", err)
	}
}

func TestGetInfo(t *testing.T) {
	t.Parallel()
	info, err := cpf.GetInfo("123.456.781-43")
	if err != nil || info.FiscalRegion != "1" || len(info.States) != 5 {
		t.Fatalf("GetInfo(region 1) = %+v, %v", info, err)
	}
	info, err = cpf.GetInfo("724.245.617-70")
	if err != nil || info.FiscalRegion != "7" || len(info.States) != 0 {
		t.Fatalf("GetInfo(region 7) = %+v, %v; want no states (DEC-76)", info, err)
	}
	if _, err := cpf.GetInfo("72424561771"); !errors.Is(err, brasilinterface.ErrInvalidCheckDigit) {
		t.Fatalf("GetInfo(bad check digit) error = %v, want invalid_check_digit", err)
	}
	if _, err := cpf.GetInfo("00000000000"); !errors.Is(err, brasilinterface.ErrInvalidInput) {
		t.Fatalf("GetInfo(all same) error = %v, want invalid_input", err)
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		if v := cpf.Generate(); !cpf.IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
	if v := cpf.Generate(cpf.WithFormatted(true)); len(v) != 14 || !cpf.IsValid(v) {
		t.Fatalf("Generate(WithFormatted) = %q", v)
	}
}

// TestGenerateRedrawsAnAllSameNumber scripts the draws: nine zero digits give 00000000000, which is all one
// digit and is redrawn; the next nine digits give 72424561770.
func TestGenerateRedrawsAnAllSameNumber(t *testing.T) {
	t.Parallel()
	script := append(make([]byte, 9), 7, 2, 4, 2, 4, 5, 6, 1, 7)
	if got := cpf.GenerateFrom(bytes.NewReader(script)); got != "72424561770" {
		t.Fatalf("GenerateFrom = %q, want 72424561770", got)
	}
}

func TestGetInfoNamesTheFirstWrongCheckDigit(t *testing.T) {
	t.Parallel()
	_, err := cpf.GetInfo("72424561735")
	if !errors.Is(err, brasilinterface.ErrInvalidCheckDigit) || rule(err) != "cpf.R3" {
		t.Fatalf("GetInfo(wrong DV1) error = %v, want invalid_check_digit with cpf.R3", err)
	}
}

// rule is the rule id of a library error, or "" for another error.
func rule(err error) string {
	var e *brasilinterface.Error
	if errors.As(err, &e) {
		return e.Rule
	}
	return ""
}
