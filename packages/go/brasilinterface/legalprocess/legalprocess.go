// Package legalprocess validates, formats and generates CNJ process numbers, the unified number of a court case:
// 20 digits, NNNNNNN-DD.AAAA.J.TR.OOOO, with a mod 97 check. Generate returns test data only: it may match a
// real case.
package legalprocess

import (
	"crypto/rand"
	"fmt"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "ddddddd-dd.dddd.d.dd.dddd"

// Separators are - . and space (C-NORM-3). A / is not one (legalProcess.R2).
var shape = &norm.Shape{
	Rule: "legalProcess.R1", SymbolRule: "legalProcess.R2",
	Separators: "-. ", Alphabet: check.Decimal, Lengths: []int{20},
}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// WithFormatted returns the masked form NNNNNNN-DD.AAAA.J.TR.OOOO instead of the 20 digits (legalProcess.R9).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// Info is the result of GetInfo. Every field is text, leading zeros kept (legalProcess.R11).
type Info struct {
	Sequence    string `json:"sequence"`
	CheckDigits string `json:"checkDigits"`
	Year        string `json:"year"`
	Branch      string `json:"branch"`
	Court       string `json:"court"`
	Unit        string `json:"unit"`
}

// IsValid reports whether v is a CNJ process number with correct check digits (legalProcess.R1 to R6). It never
// fails because of the value; a bad value gives false.
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && valid(s)
}

// Parse returns the 20-digit canonical form. It checks the shape only, not the check digits (legalProcess.R10).
// It returns invalid_input for a value of the wrong shape.
func Parse(v string) (string, error) {
	return norm.Require("legalProcess.parse", v, shape)
}

// GetInfo splits a valid number into its parts (legalProcess.R11). The shape is checked first: invalid_input
// (legalProcess.R1). A mod 97 that is not 1 is invalid_check_digit (legalProcess.R4). It looks up no segment or court.
func GetInfo(v string) (Info, error) {
	s, err := norm.Require("legalProcess.getInfo", v, shape)
	if err != nil {
		return Info{}, err
	}
	if !valid(s) {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidCheckDigit, "legalProcess.getInfo", "", "legalProcess.R4",
			"check digits do not match",
		)
	}
	return Info{
		Sequence:    s[:7],
		CheckDigits: s[7:9],
		Year:        s[9:13],
		Branch:      s[13:14],
		Court:       s[14:16],
		Unit:        s[16:20],
	}, nil
}

// Format returns NNNNNNN-DD.AAAA.J.TR.OOOO. It checks the shape only, not the check digits (legalProcess.R8).
// It returns invalid_input for a value of the wrong shape.
func Format(v string) (string, error) {
	s, err := norm.Require("legalProcess.format", v, shape)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, s), nil
}

// Generate returns a number with correct check digits (legalProcess.R3, R9): the 18 base digits are uniform
// random, and DD is 98 minus the remainder of base followed by 00. Canonical unless WithFormatted(true). Test
// data only: a generated number may match a real case.
func Generate(opts ...GenerateOption) string {
	o := norm.Options(opts)
	base := check.Chars(rand.Reader, 18, check.Decimal)
	dd := fmt.Sprintf("%02d", 98-mod97(base+"00"))
	s := base[:7] + dd + base[7:]
	if o.formatted {
		return check.Mask(mask, s)
	}
	return s
}

// mod97 is the remainder of the digit string as one integer, reduced one digit at a time so it never leaves
// the int range.
func mod97(digits string) int {
	r := 0
	for i := range len(digits) {
		r = (r*10 + int(digits[i]-'0')) % 97
	}
	return r
}

// valid is the check (legalProcess.R4): NNNNNNN, AAAA, J, TR, OOOO and DD read as one number, mod 97 is 1.
// s is canonical, so it is 20 digits.
func valid(s string) bool {
	return mod97(s[:7]+s[9:]+s[7:9]) == 1
}
