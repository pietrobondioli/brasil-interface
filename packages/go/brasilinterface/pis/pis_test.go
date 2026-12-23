package pis_test

import (
	"bytes"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/pis"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	if !pis.IsValid("100.27230.88-8") {
		t.Error("IsValid(100.27230.88-8) = false, want true")
	}
	if pis.IsValid("00000000000") {
		t.Error("IsValid(00000000000) = true, want false (pis.R6)")
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		if v := pis.Generate(); !pis.IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
}

// TestGenerateRedrawsAnAllSameNumber scripts the draws: ten zero digits give 00000000000, which is all one
// digit and is redrawn; the next ten digits are the gold base 1002723088.
func TestGenerateRedrawsAnAllSameNumber(t *testing.T) {
	t.Parallel()
	script := append(make([]byte, 10), 1, 0, 0, 2, 7, 2, 3, 0, 8, 8)
	if got := pis.GenerateFrom(bytes.NewReader(script)); got != "10027230888" {
		t.Fatalf("GenerateFrom = %q, want 10027230888", got)
	}
}
