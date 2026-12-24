package cst_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cst"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		"000", "102", "590", "500", "051", "090", "040", "041", "015", "053", "061", "070", " 590 ",
	} {
		if !cst.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"012", "013", "052", "072", "074", "101", "900", "930", "00", "0000", "A00", "0A0", "0.00", "/00", "", "   ",
	} {
		if cst.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}
