// Package passport checks Brazilian passport numbers: two letters, then six digits, 8 characters after normalisation
// (passport.R1 to R7). The number has no check digit, so a valid shape is all this package can confirm. Generate
// returns test data only.
package passport

import (
	"crypto/rand"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// letterRule is the rule a non-letter in the first two places breaks (passport.R2).
const letterRule = "passport.R2"

var shape = &norm.Shape{
	Separators: " ", Upper: true, Alphabet: check.AlnumUpper, DigitTail: 6, Lengths: []int{8},
	Rule: "passport.R1", SymbolRule: letterRule, AlphabetRule: letterRule,
}

// canonical is the 8-character form of v, or invalid_input naming the rule it breaks: R1 for the shape, R2 when a
// place that must be a letter is not one.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		// R1 is checked first. Reason is only asked when the length and digits hold, so a bad letter is R2.
		rule := shape.Rule
		if rightShape(v) {
			rule = norm.Reason(v, shape)
		}
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value has the wrong shape")
	}
	if !isCapital(c[0]) || !isCapital(c[1]) {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", letterRule, "the first two characters are not letters",
		)
	}
	return c, nil
}

// rightShape reports whether v has 8 characters after the spaces are dropped, the last six digits (passport.R1).
// It counts characters, not bytes, so a non-ASCII letter in the series still reaches R2.
func rightShape(v string) bool {
	r := []rune(strings.ReplaceAll(norm.Trim(v), " ", ""))
	return len(r) == 8 && norm.Digits(string(r[2:]))
}

func isCapital(b byte) bool {
	return b >= 'A' && b <= 'Z'
}

// IsValid reports whether v is a passport number after normalisation: two letters, then six digits (passport.R1,
// R2, R6). A bad value gives false.
func IsValid(v string) bool {
	_, err := canonical("passport.isValid", v)
	return err == nil
}

// Format returns the canonical 8-character form, upper case and with no spaces (passport.R5). A value that breaks
// R1 or R2 is invalid_input.
func Format(v string) (string, error) {
	return canonical("passport.format", v)
}

// Parse returns the same canonical form as Format (passport.R5).
func Parse(v string) (string, error) {
	return canonical("passport.parse", v)
}

// Generate returns a random number: two letters from A to Z, then six digits (passport.R7). Test data only.
func Generate() string {
	return check.Chars(rand.Reader, 2, check.Upper) + check.Chars(rand.Reader, 6, check.Decimal)
}
