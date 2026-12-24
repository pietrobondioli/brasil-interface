package norm_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Invalid UTF-8 is not a value (C-NORM-1): Bounded and Canonical refuse it, and Reason names the length or type rule,
// not the symbol rule a decoded U+FFFD would give.
func TestInvalidUTF8IsNotText(t *testing.T) {
	t.Parallel()
	s := &norm.Shape{
		Rule:         "x.R9",
		SymbolRule:   "x.R3",
		AlphabetRule: "x.R4",
		LengthRule:   "x.R2",
		Alphabet:     "0123456789",
		Lengths:      []int{3},
	}
	for _, v := range []string{"\xff", "1\xc3", "\xed\xa0\x80"} {
		if _, ok := norm.Bounded(v); ok {
			t.Errorf("Bounded(%q) ok, want false", v)
		}
		if _, ok := norm.Canonical(v, s); ok {
			t.Errorf("Canonical(%q) ok, want false", v)
		}
		if got := norm.Reason(v, s); got != "x.R2" {
			t.Errorf("Reason(%q) = %s, want x.R2", v, got)
		}
	}
}
