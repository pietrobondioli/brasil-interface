// Package renavam validates RENAVAM numbers (11 digits, the last one a check digit). Generate returns
// test data only: it can belong to a real vehicle.
package renavam

import (
	"crypto/rand"
	"strconv"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// A 9-digit historical code is padded with 00 on the left (renavam.R3).
var shape = &norm.Shape{Rule: "renavam.R1", Separators: " ", Alphabet: check.Decimal, Lengths: []int{9, 11}}

var weights = []int{3, 2, 9, 8, 7, 6, 5, 4, 3, 2}

// IsValid reports whether v is a valid RENAVAM (renavam.R1 to renavam.R7).
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	if !ok {
		return false
	}
	if len(s) == 9 {
		s = "00" + s
	}
	return checkDigit(s[:10]) == check.Value(s[10])
}

// Generate returns a random valid RENAVAM with 11 digits. Test data only.
func Generate() string {
	base := check.Chars(rand.Reader, 10, check.Decimal)
	return base + strconv.Itoa(checkDigit(base))
}

// checkDigit is (s * 10) mod 11 with remainder 10 giving 0 (renavam.R6).
func checkDigit(base string) int {
	r := check.WeightedSum(base, weights) * 10 % 11
	if r == 10 {
		return 0
	}
	return r
}
