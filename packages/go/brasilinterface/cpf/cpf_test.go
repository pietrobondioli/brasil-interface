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
	for _, v := range []string{"172.868.097-25", " 17286809725 ", "886.771.867-35"} {
		if !cpf.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{"", "17286809726", "00000000000", "1728680972X", "１７２８６８０９７２５"} {
		if cpf.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	got, err := cpf.Format("17286809725")
	if err != nil || got != "172.868.097-25" {
		t.Fatalf("Format = %q, %v", got, err)
	}
	got, err = cpf.Format("17286809725", cpf.WithObfuscate(true))
	if err != nil || got != "***.868.097-**" {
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
	info, err = cpf.GetInfo("172.868.097-25")
	if err != nil || info.FiscalRegion != "7" || len(info.States) != 0 {
		t.Fatalf("GetInfo(region 7) = %+v, %v; want no states (DEC-76)", info, err)
	}
	if _, err := cpf.GetInfo("17286809726"); !errors.Is(err, brasilinterface.ErrInvalidCheckDigit) {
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
// digit and is redrawn; the next nine digits give 17286809725.
func TestGenerateRedrawsAnAllSameNumber(t *testing.T) {
	t.Parallel()
	script := append(make([]byte, 9), 1, 7, 2, 8, 6, 8, 0, 9, 7)
	if got := cpf.GenerateFrom(bytes.NewReader(script)); got != "17286809725" {
		t.Fatalf("GenerateFrom = %q, want 17286809725", got)
	}
}

func TestGetInfoNamesTheFirstWrongCheckDigit(t *testing.T) {
	t.Parallel()
	_, err := cpf.GetInfo("91642478735")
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
