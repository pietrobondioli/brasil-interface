package cnh_test

import (
	"bytes"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cnh"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	if !cnh.IsValid("52361898337") {
		t.Error("IsValid(52361898337) = false, want true (test vector)")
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
// digit and is redrawn; the next nine digits are the base 523618983.
func TestGenerateRedrawsAnAllSameNumber(t *testing.T) {
	t.Parallel()
	script := append(make([]byte, 9), 5, 2, 3, 6, 1, 8, 9, 8, 3)
	if got := cnh.GenerateFrom(bytes.NewReader(script)); got != "52361898337" {
		t.Fatalf("GenerateFrom = %q, want 52361898337", got)
	}
}
