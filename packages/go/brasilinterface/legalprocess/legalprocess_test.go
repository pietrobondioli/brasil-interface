package legalprocess_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/legalprocess"
)

// caseNumber is a valid number with the usual masked form.
const caseNumber = "0122386-69.2025.1.00.0000"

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
		" 0122386-69.2025.1.00.0000 ",
		"01223866920251000000",
		"5001972-51.2026.4.03.6316",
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
		"", "0122386-70.2025.1.00.0000", "0122386/69.2025.1.00.0000", "0122386-69.2025.1.00.000",
		"0122386-69.2025.1.00.00000", "0122386a-69.2025.1.00.0000", "０122386-69.2025.1.00.0000",
		strings.Repeat("1", 257),
	} {
		if legalprocess.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	got, err := legalprocess.Format("01223866920251000000")
	if err != nil || got != caseNumber {
		t.Fatalf("Format = %q, %v", got, err)
	}
	got, err = legalprocess.Format(" 0122386-69.2025.1.00.0000 ")
	if err != nil || got != caseNumber {
		t.Fatalf("Format(separators and blanks) = %q, %v", got, err)
	}
	// Format checks the shape only, not the check digits (legalProcess.R8).
	got, err = legalprocess.Format("0122386-70.2025.1.00.0000")
	if err != nil || got != "0122386-70.2025.1.00.0000" {
		t.Fatalf("Format(bad check digits) = %q, %v; want it formatted", got, err)
	}
}

func TestFormatRaisesR1(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"", "0122386-69.2025.1.00.000", "0122386/69.2025.1.00.0000", strings.Repeat("1", 257)} {
		_, err := legalprocess.Format(v)
		wantInvalidInput(t, err)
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
