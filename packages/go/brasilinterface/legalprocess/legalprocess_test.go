package legalprocess_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/legalprocess"
)

// caseNumber is a valid number with the usual masked form.
const caseNumber = "7244320-69.2025.1.00.0000"

// wantInvalidInput fails the test unless err is invalid_input for legalProcess.format, naming legalProcess.R1.
func wantInvalidInput(t *testing.T, err error) {
	t.Helper()
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) {
		t.Fatalf("error = %v, want a *brasilinterface.Error", err)
	}
	if lib.Kind != brasilinterface.KindInvalidInput || lib.Rule != "legalProcess.R1" {
		t.Errorf("error = %+v, want invalid_input legalProcess.R1", lib)
	}
	if lib.Function != "legalProcess.format" {
		t.Errorf("function = %q, want legalProcess.format", lib.Function)
	}
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		caseNumber,
		" 7244320-69.2025.1.00.0000 ",
		"72443206920251000000",
		"7654321-75.2026.4.03.0001",
		// r = 0 and r = 1 alternative check digits (legalProcess.R5).
		"0000073-01.2025.8.26.0000",
		"0000086-00.2025.8.26.0000",
		"0000060-99.2025.8.26.0000",
	} {
		if !legalprocess.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "7244320-70.2025.1.00.0000", "7244320/69.2025.1.00.0000", "7244320-69.2025.1.00.000",
		"7244320-69.2025.1.00.00000", "7244320a-69.2025.1.00.0000", "８252831-39.2025.1.00.0000",
		strings.Repeat("1", 257),
	} {
		if legalprocess.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	got, err := legalprocess.Format("72443206920251000000")
	if err != nil || got != caseNumber {
		t.Fatalf("Format = %q, %v", got, err)
	}
	got, err = legalprocess.Format(" 7244320-69.2025.1.00.0000 ")
	if err != nil || got != caseNumber {
		t.Fatalf("Format(separators and blanks) = %q, %v", got, err)
	}
	// Format checks the shape only, not the check digits (legalProcess.R8).
	got, err = legalprocess.Format("7244320-70.2025.1.00.0000")
	if err != nil || got != "7244320-70.2025.1.00.0000" {
		t.Fatalf("Format(bad check digits) = %q, %v; want it formatted", got, err)
	}
}

func TestFormatRaisesR1(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"", "7244320-69.2025.1.00.000", strings.Repeat("1", 257)} {
		_, err := legalprocess.Format(v)
		wantInvalidInput(t, err)
	}
	_, err := legalprocess.Format("7244320/69.2025.1.00.0000")
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Rule != "legalProcess.R2" {
		t.Errorf("Format(slash) = %v, want invalid_input legalProcess.R2", err)
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		plain := legalprocess.Generate()
		if len(plain) != 20 || !legalprocess.IsValid(plain) {
			t.Fatalf("Generate() = %q, not a valid 20-digit number", plain)
		}
		masked := legalprocess.Generate(legalprocess.WithFormatted(true))
		if len(masked) != 25 || !legalprocess.IsValid(masked) || masked[7] != '-' || masked[10] != '.' {
			t.Fatalf("Generate(WithFormatted) = %q, not a valid masked number", masked)
		}
	}
}

func TestParseGivesTheTwentyDigitsAndChecksTheShapeOnly(t *testing.T) {
	t.Parallel()
	got, err := legalprocess.Parse(" 7244320-69.2025.1.00.0000 ")
	if err != nil || got != "72443206920251000000" {
		t.Fatalf("Parse = %q, %v", got, err)
	}
	// Parse does not run the mod 97 check (legalProcess.R10).
	got, err = legalprocess.Parse("7244320-00.2025.1.00.0000")
	if err != nil || got != "72443200020251000000" {
		t.Fatalf("Parse(bad check digits) = %q, %v", got, err)
	}
	if _, err := legalprocess.Parse("7244320/70.2025.1.00.0000"); !errors.Is(err, brasilinterface.ErrInvalidInput) {
		t.Fatalf("Parse(slash) error = %v, want invalid_input", err)
	}
}

func TestGetInfoSplitsTheNumberKeepingLeadingZeros(t *testing.T) {
	t.Parallel()
	info, err := legalprocess.GetInfo("8676168-34.2008.9.21.0000")
	want := legalprocess.Info{
		Sequence: "8676168", CheckDigits: "34", Year: "2008", Branch: "9", Court: "21", Unit: "0000",
	}
	if err != nil || info != want {
		t.Fatalf("GetInfo = %+v, %v", info, err)
	}
}

func TestGetInfoNamesR4ForAWrongCheckDigit(t *testing.T) {
	t.Parallel()
	_, err := legalprocess.GetInfo("7244320-00.2025.1.00.0000")
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidCheckDigit || lib.Rule != "legalProcess.R4" {
		t.Fatalf("GetInfo(bad check digits) error = %v, want invalid_check_digit legalProcess.R4", err)
	}
	if lib.Function != "legalProcess.getInfo" {
		t.Errorf("function = %q, want legalProcess.getInfo", lib.Function)
	}
}

func TestGetInfoShapeErrorIsInvalidInput(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"", "7244320-69.2025.1.00.00", "7244320/70.2025.1.00.0000"} {
		if _, err := legalprocess.GetInfo(v); !errors.Is(err, brasilinterface.ErrInvalidInput) {
			t.Errorf("GetInfo(%q) error = %v, want invalid_input", v, err)
		}
	}
}
