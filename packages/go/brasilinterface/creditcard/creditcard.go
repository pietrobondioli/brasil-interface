// Package creditcard checks the number (PAN) of a payment card: 12 to 19 digits and the Luhn check digit
// (creditCard.R1 to R7). It does not check the brand, the BIN or the issuer, so a number that passes may not exist
// (creditCard.R6).
package creditcard

import (
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

var shape = &norm.Shape{
	Rule: "creditCard.R1", Separators: " ", Alphabet: check.Decimal, Lengths: []int{12, 13, 14, 15, 16, 17, 18, 19},
}

// IsValid reports whether v is a card number: 12 to 19 digits after normalisation, and a Luhn sum divisible by 10
// (creditCard.R1 to R4). A bad value is false and never raises (creditCard.R7).
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && luhn(s)
}

// luhn reports whether the digits of s pass the Luhn sum (creditCard.R3, R4). Counting from the right, every second
// digit is doubled, and a product above 9 loses 9.
func luhn(s string) bool {
	sum := 0
	for i := range len(s) {
		d := check.Value(s[len(s)-1-i])
		if i%2 == 1 {
			d *= 2
			if d > 9 {
				d -= 9
			}
		}
		sum += d
	}
	return sum%10 == 0
}
