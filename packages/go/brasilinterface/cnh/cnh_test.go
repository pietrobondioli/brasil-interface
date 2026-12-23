package cnh_test

import (
	"bytes"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cnh"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	if !cnh.IsValid("62472927637") {
		t.Error("IsValid(62472927637) = false, want true (gold vector)")
	}
	if cnh.IsValid("00000000000") {
		t.Error("IsValid(00000000000) = true, want false (cnh.R6)")
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		if v := cnh.Generate(); !cnh.IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
}

// TestGenerateRedrawsAnAllSameNumber scripts the draws: nine zero digits give 00000000000, which is all one
// digit and is redrawn; the next nine digits are the gold base 624729276.
func TestGenerateRedrawsAnAllSameNumber(t *testing.T) {
	t.Parallel()
	script := append(make([]byte, 9), 6, 2, 4, 7, 2, 9, 2, 7, 6)
	if got := cnh.GenerateFrom(bytes.NewReader(script)); got != "62472927637" {
		t.Fatalf("GenerateFrom = %q, want 62472927637", got)
	}
}
