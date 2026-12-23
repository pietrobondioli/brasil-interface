package creditcard_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/creditcard"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	valid := []string{
		"4242424242424242", "5555555555554444", "378282246310005", "6011111111111117", "3566002020360505",
		"4000000000000002", "4242 4242 4242 4242", " 4242424242424242 ", "424242424242", "4242424242424242428",
		"0000000000000000",
	}
	for _, v := range valid {
		if !creditcard.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
}

func TestIsValidRejectsBadValues(t *testing.T) {
	t.Parallel()
	invalid := []string{
		"", "   ", "4242-4242-4242-4242", "4242424242424243", "42424242424", "42424242424242424242", "4242a42424242424",
		"4242\u00a04242424242424", "４２４２４２４２４２４２４２", "4242.4242.4242.4242",
	}
	for _, v := range invalid {
		if creditcard.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}
