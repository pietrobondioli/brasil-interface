// Package check holds the arithmetic the check-digit rules share: weighted sums, mod 11, masks and random draws.
package check

import (
	"io"
	"strings"
)

// Decimal is the ASCII digit alphabet (C-NORM-4).
const Decimal = "0123456789"

// Upper is the ASCII capital letters A to Z.
const Upper = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

// AlnumUpper is the alphabet of CNPJ positions 1-12 (cnpj.R1).
const AlnumUpper = Decimal + Upper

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

// WeightsFromRight returns n weights, 2 to 9 cycling from the right, so the last one is 2 (nfeKey.R5, nfseKey.R8).
func WeightsFromRight(n int) []int {
	w := make([]int, n)
	for i := range w {
		w[i] = (n-1-i)%8 + 2
	}
	return w
}

// KeyCheckDigit is the check digit of an access key body: Mod11 of the weighted sum with WeightsFromRight.
func KeyCheckDigit(body string) int {
	return Mod11(WeightedSum(body, WeightsFromRight(len(body))))
}

// AllSame reports whether every byte of s is the same. s is never empty here.
func AllSame(s string) bool {
	return strings.Count(s, s[:1]) == len(s)
}

// Chars returns n characters drawn uniformly from alphabet, one byte of r per draw. Bytes at or above the
// largest multiple of len(alphabet) are rejected, so no character is favoured. r is crypto/rand.Reader in
// production; a read error means the source is broken, so Chars panics.
func Chars(r io.Reader, n int, alphabet string) string {
	limit := 256 - 256%len(alphabet)
	out := make([]byte, 0, n)
	buf := make([]byte, 1)
	for len(out) < n {
		if _, err := io.ReadFull(r, buf); err != nil {
			panic(err)
		}
		if int(buf[0]) < limit {
			out = append(out, alphabet[int(buf[0])%len(alphabet)])
		}
	}
	return string(out)
}

// Mask writes chars into pattern: each 'd' takes the next character, other pattern bytes stay.
func Mask(pattern, chars string) string {
	out := make([]byte, 0, len(pattern))
	next := 0
	for i := range len(pattern) {
		c := pattern[i]
		if c == 'd' {
			c = chars[next]
			next++
		}
		out = append(out, c)
	}
	return string(out)
}
