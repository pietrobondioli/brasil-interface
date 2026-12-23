package csosn_test

import (
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/csosn"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"101", "102", "103", "201", "202", "203", "300", "400", "500", "900", " 101 "} {
		if !csosn.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"104", "000", "012", "1001", "10", "A01", "1 01", "", strings.Repeat(" ", 257) + "101",
	} {
		if csosn.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}
