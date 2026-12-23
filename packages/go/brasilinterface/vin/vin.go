// Package vin checks the Vehicle Identification Number (VIN, chassi): 17 characters, a model year code in position 10,
// and in strict mode the check digit in position 9 (vin.R1 to R9).
package vin

import (
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// alphabet is the VIN alphabet: the capitals without I, O and Q, and the digits (vin.R2).
const alphabet = "ABCDEFGHJKLMNPRSTUVWXYZ" + check.Decimal

// modelYears are the model year codes of position 10 (vin.R4). U, Z and 0 are not among them.
const modelYears = "ABCDEFGHJKLMNPRSTVWXY" + "123456789"

var shape = &norm.Shape{
	Rule: "vin.R1", Separators: " ", Upper: true, Alphabet: alphabet, Lengths: []int{17},
}

// weights are the position weights of the check digit (vin.R7). Position 9 has weight 0.
var weights = []int{8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2}

// transliteration is the value of each letter in the check digit sum (vin.R8). Digits are their own value.
var transliteration = map[byte]int{
	'A': 1, 'B': 2, 'C': 3, 'D': 4, 'E': 5, 'F': 6, 'G': 7, 'H': 8,
	'J': 1, 'K': 2, 'L': 3, 'M': 4, 'N': 5, 'P': 7, 'R': 9,
	'S': 2, 'T': 3, 'U': 4, 'V': 5, 'W': 6, 'X': 7, 'Y': 8, 'Z': 9,
}

// Mode selects how much IsValid checks (vin.R5, R6). The zero value is the default, permissive. Mode has no other
// values, so a mode the package does not know cannot be built.
type Mode struct{ name string }

// The modes. ModePermissive does not check position 9; ModeStrict also checks it against the check digit.
var (
	ModePermissive = Mode{"permissive"}
	ModeStrict     = Mode{"strict"}
)

// IsValidOption configures IsValid.
type IsValidOption func(*isValidOptions)

type isValidOptions struct {
	mode Mode
}

// WithMode sets the mode. The default is ModePermissive.
func WithMode(m Mode) IsValidOption {
	return func(o *isValidOptions) { o.mode = m }
}

// IsValid reports whether v is a valid VIN after normalisation: 17 characters of the alphabet, and a model year
// code in position 10 (vin.R1 to R4). In ModeStrict the check digit in position 9 must also match (vin.R6). The
// value is trimmed and upper-cased first. A bad value is false.
func IsValid(v string, opts ...IsValidOption) bool {
	o := norm.Options(opts)
	s, ok := norm.Canonical(v, shape)
	return ok && strings.IndexByte(modelYears, s[9]) >= 0 && (o.mode.name != "strict" || s[8] == checkDigit(s))
}

// checkDigit is the character position 9 must hold in strict mode (vin.R7): the weighted sum mod 11, where a
// remainder of 10 is X.
func checkDigit(s string) byte {
	sum := 0
	for i, w := range weights {
		sum += value(s[i]) * w
	}
	if r := sum % 11; r != 10 {
		return check.Decimal[r]
	}
	return 'X'
}

// value is the number a canonical character counts for in the check digit sum (vin.R8).
func value(c byte) int {
	if n, ok := transliteration[c]; ok {
		return n
	}
	return check.Value(c)
}
