package renavam_test

import (
	"strconv"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/renavam"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	if !renavam.IsValid("63977791104") {
		t.Error("IsValid(63977791104) = false, want true")
	}
	if renavam.IsValid("6397779110") {
		t.Error("IsValid with 10 digits = true, want false (renavam.R4)")
	}
}

// TestPadding checks a 9-digit historical code: it is accepted when its 00-padded form is valid (renavam.R3).
func TestPadding(t *testing.T) {
	t.Parallel()
	const head = "06397779" // 8 digits; the padded base is "00" + head
	padded := "00" + head
	sum := 0
	for i, w := range []int{3, 2, 9, 8, 7, 6, 5, 4, 3, 2} {
		d, _ := strconv.Atoi(padded[i : i+1])
		sum += d * w
	}
	dv := sum * 10 % 11
	if dv == 10 {
		dv = 0
	}
	code := head + strconv.Itoa(dv)
	if !renavam.IsValid(code) {
		t.Fatalf("IsValid(%q) = false, want true for the padded form %q", code, "00"+code)
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		if v := renavam.Generate(); !renavam.IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
}
