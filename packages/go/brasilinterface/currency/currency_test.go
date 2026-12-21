package currency_test

import (
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/currency"
)

// TestAssignedValueChangesNothing assigns to currency.FourteenCatorze, as any program can. The library reads
// the name the value was built with, so both values keep their meaning.
func TestAssignedValueChangesNothing(t *testing.T) {
	t.Setenv("BRASIL_INTERFACE_SERIAL", "1") // the package variable is shared, so this test is not parallel
	catorze := currency.FourteenCatorze
	t.Cleanup(func() { currency.FourteenCatorze = catorze })
	currency.FourteenCatorze = currency.FourteenQuatorze
	if got, err := currency.ConvertToWords("14", currency.WithFourteen(catorze)); err != nil || got != "catorze reais" {
		t.Errorf("catorze = %q, %v", got, err)
	}
	if got, err := currency.ConvertToWords("14"); err != nil || got != "quatorze reais" {
		t.Errorf("default = %q, %v", got, err)
	}
}
