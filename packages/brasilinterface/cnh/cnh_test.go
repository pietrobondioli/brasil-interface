package cnh

import "testing"

func TestIsValid(t *testing.T) {
	if !IsValid("62472927637") {
		t.Error("IsValid(62472927637) = false, want true (gold vector)")
	}
	if IsValid("00000000000") {
		t.Error("IsValid(00000000000) = true, want false (cnh.R6)")
	}
}

func TestGenerateIsValid(t *testing.T) {
	for range 200 {
		if v := Generate(); !IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
}
