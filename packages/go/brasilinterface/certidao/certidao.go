// Package certidao validates, formats, parses and inspects the CNM, the Código Nacional de Matrícula of a property: 16
// digits shown CCCCCC.L.NNNNNNN-DD (certidao.R1 to certidao.R9). Format and Parse check the shape and the book only.
package certidao

import (
	"fmt"
	"unicode/utf8"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dddddd.d.ddddddd-dd"

var shape = &norm.Shape{
	Rule: "certidao.R1", OtherRule: "certidao.R2", LetterRule: "certidao.R1",
	Alphabet: check.Decimal, Lengths: []int{16},
}

// CnmInfo is the result of GetInfo: the four text fields of a CNM (certidao.R8).
type CnmInfo struct {
	CNS         string `json:"cns"`
	Book        string `json:"book"`
	Number      string `json:"number"`
	CheckDigits string `json:"checkDigits"`
}

// Format returns CCCCCC.L.NNNNNNN-DD. It checks the shape and the book, not the check digits (certidao.R6).
func Format(v string) (string, error) {
	c, err := canonical("certidao.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 16 digits. It checks the shape and the book, not the check digits (certidao.R7).
func Parse(v string) (string, error) {
	return canonical("certidao.parse", v)
}

// GetInfo returns the four fields of a valid CNM (certidao.R8). A DD that R4 does not give is invalid_check_digit.
func GetInfo(v string) (CnmInfo, error) {
	c, err := canonical("certidao.getInfo", v)
	if err != nil {
		return CnmInfo{}, err
	}
	if checkDigits(c[:14]) != c[14:] {
		return CnmInfo{}, norm.Fail(
			brasilinterface.KindInvalidCheckDigit, "certidao.getInfo", "", "certidao.R4", "check digits do not match",
		)
	}
	return CnmInfo{CNS: c[:6], Book: c[6:7], Number: c[7:14], CheckDigits: c[14:]}, nil
}

// canonical is the 16 digits of v, with the book checked (certidao.R3). The mask is taken off first (DEC-292).
func canonical(fn, v string) (string, error) {
	u := unmask(v)
	c, ok := norm.Canonical(u, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(u, shape), "value has the wrong shape",
		)
	}
	if c[6] != '2' && c[6] != '3' {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "certidao.R3", "the book is not 2 or 3")
	}
	return c, nil
}

// unmask is v without its separators when v, trimmed, is exactly the masked form (DEC-292). Any other v is returned
// as it is, so a separator in another place is still refused (certidao.R2).
func unmask(v string) string {
	t, ok := norm.Bounded(v)
	runes := []rune(t)
	if !ok || len(runes) != len(mask) {
		return v
	}
	var b []byte
	for i, r := range runes {
		if mask[i] == 'd' {
			b = utf8.AppendRune(b, r)
		} else if r != rune(mask[i]) {
			return v
		}
	}
	return string(b)
}

// checkDigits is DD, the check digits of the 14-digit number n (certidao.R4): 98 - ((n x 100) mod 97), as two digits.
func checkDigits(n string) string {
	r := 0
	for i := range len(n) {
		r = (r*10 + check.Value(n[i])) % 97
	}
	return fmt.Sprintf("%02d", 98-((3*r)%97))
}
