// Package cnh validates CNH driving licence numbers (11 digits, 2 check digits). Generate returns test
// data only: it can belong to a real person. There is no sourced display mask, so there is no Format.
package cnh

import (
	"crypto/rand"
	"io"
	"strconv"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

var shape = &norm.Shape{
	Rule: "cnh.R1", SymbolRule: "cnh.R3", AlphabetRule: "cnh.R2",
	Separators: " ", Alphabet: check.Decimal, Lengths: []int{11},
}

var (
	w1 = []int{9, 8, 7, 6, 5, 4, 3, 2, 1}
	w2 = []int{1, 2, 3, 4, 5, 6, 7, 8, 9}
)

// IsValid reports whether v is a valid CNH: 11 digits, both check digits (cnh.R4, cnh.R5), not all the same (cnh.R6).
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && valid(s)
}

// Parse returns the 11-digit canonical form. It checks the shape only (cnh.R10).
func Parse(v string) (string, error) {
	return norm.Require("cnh.parse", v, shape)
}

// Generate returns a random valid CNH. Test data only.
func Generate() string {
	return generateWith(rand.Reader)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader) string {
	for {
		base := check.Chars(r, 9, check.Decimal)
		dv1, dv2 := checkDigits(base)
		s := base + strconv.Itoa(dv1) + strconv.Itoa(dv2)
		if !check.AllSame(s) {
			return s
		}
	}
}

// checkDigits returns DV1 and DV2 for the 9 base digits (cnh.R4, cnh.R5). When the remainder of DV1 is
// 10, DV1 is 0 and the step dsc is 2, which DV2 subtracts.
func checkDigits(base string) (dv1, dv2 int) {
	r1 := check.WeightedSum(base, w1) % 11
	dsc := 0
	dv1 = r1
	if r1 == 10 {
		dv1, dsc = 0, 2
	}
	dv2 = check.WeightedSum(base, w2)%11 - dsc
	if dv2 < 0 {
		dv2 += 11
	}
	if dv2 >= 10 {
		dv2 = 0
	}
	return dv1, dv2
}

func valid(s string) bool {
	if check.AllSame(s) {
		return false
	}
	dv1, dv2 := checkDigits(s[:9])
	return dv1 == check.Value(s[9]) && dv2 == check.Value(s[10])
}
