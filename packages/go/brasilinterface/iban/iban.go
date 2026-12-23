// Package iban checks the Brazilian IBAN: 29 characters, starting with BR, with two check digits (mod 97) and the
// bank account (iban.R1 to R7).
package iban

import (
	"regexp"
	"unicode/utf8"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info holds the parts of a valid IBAN, by position (R5 to R7).
type Info struct {
	Ispb        string `json:"ispb"`
	Branch      string `json:"branch"`
	Account     string `json:"account"`
	AccountType string `json:"accountType"`
	Holder      string `json:"holder"`
}

const mask = "dddd dddd dddd dddd dddd dddd dddd d"

var shape = &norm.Shape{
	Separators: " ", Upper: true, Alphabet: check.AlnumUpper, Lengths: []int{29}, Rule: "iban.R1",
}

var pattern = regexp.MustCompile(`^BR\d{25}[0-9A-Z]{2}$`)

// parts are the prefixes of the IBAN pattern, each with the rule its last part breaks (iban.R2 to R9). A value
// breaks the first part it does not match, after the length (iban.R1).
var parts = []struct {
	prefix *regexp.Regexp
	rule   string
}{
	{regexp.MustCompile(`^BR`), "iban.R2"},
	{regexp.MustCompile(`^BR\d{2}`), "iban.R3"},
	{regexp.MustCompile(`^BR\d{2}\d{8}`), "iban.R5"},
	{regexp.MustCompile(`^BR\d{2}\d{8}\d{5}`), "iban.R6"},
	{regexp.MustCompile(`^BR\d{2}\d{8}\d{5}\d{10}`), "iban.R7"},
	{regexp.MustCompile(`^BR\d{2}\d{8}\d{5}\d{10}[0-9A-Z]`), "iban.R8"},
}

// brokenRule is the rule the value v breaks: iban.R1 for its type, cap or length, else the first part that fails.
func brokenRule(v string) string {
	t, ok := norm.Bounded(v)
	if !ok {
		return shape.Rule
	}
	s := norm.Fold(t, shape)
	if utf8.RuneCountInString(s) != 29 {
		return shape.Rule
	}
	for _, p := range parts {
		if !p.prefix.MatchString(s) {
			return p.rule
		}
	}
	return "iban.R9"
}

// canonical is the canonical form of v, or invalid_input naming the rule v breaks.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok || !pattern.MatchString(c) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", brokenRule(v), "value has the wrong shape")
	}
	return c, nil
}

// checkPair is the two check digits as a number (R3).
func checkPair(c string) int {
	return int(c[2]-'0')*10 + int(c[3]-'0')
}

// mod97 is the number mod 97 of the value moved to the end, each letter as A=10 to Z=35 (R4).
func mod97(c string) int {
	rotated := c[4:] + "BR" + c[2:4]
	r := 0
	for i := range len(rotated) {
		if ch := rotated[i]; ch >= 'A' {
			r = (r*100 + int(ch-'A') + 10) % 97
		} else {
			r = (r*10 + int(ch-'0')) % 97
		}
	}
	return r
}

// checkOK holds when the pair is 02 to 98 and the mod-97 check is 1 (R3, R4).
func checkOK(c string) bool {
	p := checkPair(c)
	return p >= 2 && p <= 98 && mod97(c) == 1
}

// IsValid reports whether v is a Brazilian IBAN with the right check digits. A bad value gives false.
func IsValid(v string) bool {
	c, err := canonical("iban.isValid", v)
	return err == nil && checkOK(c)
}

// Format returns the canonical form in groups of four, separated by a space. It does not check the check digits.
func Format(v string) (string, error) {
	c, err := canonical("iban.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 29-character canonical form. It does not check the check digits.
func Parse(v string) (string, error) {
	return canonical("iban.parse", v)
}

// GetInfo returns the ISPB, branch, account, account type and holder of a valid IBAN. A wrong check pair is
// invalid_check_digit: iban.R3 when the pair is out of range, iban.R4 otherwise.
func GetInfo(v string) (Info, error) {
	c, err := canonical("iban.getInfo", v)
	if err != nil {
		return Info{}, err
	}
	if !checkOK(c) {
		rule := "iban.R4"
		if p := checkPair(c); p < 2 || p > 98 {
			rule = "iban.R3"
		}
		msg := "check digits do not match"
		return Info{}, norm.Fail(brasilinterface.KindInvalidCheckDigit, "iban.getInfo", "", rule, msg)
	}
	return Info{
		Ispb:        c[4:12],
		Branch:      c[12:17],
		Account:     c[17:27],
		AccountType: c[27:28],
		Holder:      c[28:],
	}, nil
}
