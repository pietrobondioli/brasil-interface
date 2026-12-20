package pis

import "testing"

func TestIsValid(t *testing.T) {
	if !IsValid("100.27230.88-8") {
		t.Error("IsValid(100.27230.88-8) = false, want true")
	}
	if IsValid("00000000000") {
		t.Error("IsValid(00000000000) = true, want false (pis.R6)")
	}
}

func TestGenerateIsValid(t *testing.T) {
	for range 200 {
		if v := Generate(); !IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
}
