// Package check holds the arithmetic the check-digit rules share: weighted sums, mod 11, masks and random draws.
package check

import (
	"crypto/rand"
	"strings"
)

// Decimal is the ASCII digit alphabet (C-NORM-4).
const Decimal = "0123456789"

// AlnumUpper is the alphabet of CNPJ positions 1-12 (cnpj.R1).
const AlnumUpper = Decimal + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

// Value is the character value: code minus 48, so 0-9 give 0-9 and A-Z give 17-42 (cnpj.R4).
func Value(c byte) int {
	return int(c) - '0'
}

// WeightedSum multiplies the value of s[i] by w[i] for every weight and returns the sum.
func WeightedSum(s string, w []int) int {
	sum := 0
	for i, wi := range w {
		sum += Value(s[i]) * wi
	}
	return sum
}

// Mod11 is the mod-11 check digit: 0 for a remainder of 0 or 1, else 11 minus the remainder.
func Mod11(sum int) int {
	r := sum % 11
	if r < 2 {
		return 0
	}
	return 11 - r
}

// AllSame reports whether every byte of s is the same. s is never empty here.
func AllSame(s string) bool {
	return strings.Count(s, s[:1]) == len(s)
}

// Chars returns n characters drawn uniformly from alphabet with crypto/rand. Bytes at or above the
// largest multiple of len(alphabet) are rejected, so no character is favoured.
func Chars(n int, alphabet string) string {
	limit := 256 - 256%len(alphabet)
	var b strings.Builder
	buf := make([]byte, 1)
	for b.Len() < n {
		_, _ = rand.Read(buf) // Go 1.24+: rand.Read never returns an error; it crashes instead
		if int(buf[0]) < limit {
			b.WriteByte(alphabet[int(buf[0])%len(alphabet)])
		}
	}
	return b.String()
}

// Mask writes chars into pattern: each 'd' takes the next character, other pattern bytes stay.
func Mask(pattern, chars string) string {
	var b strings.Builder
	next := 0
	for i := range len(pattern) {
		if pattern[i] == 'd' {
			b.WriteByte(chars[next])
			next++
			continue
		}
		b.WriteByte(pattern[i])
	}
	return b.String()
}
