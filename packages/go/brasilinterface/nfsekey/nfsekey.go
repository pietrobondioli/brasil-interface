// Package nfsekey validates, parses and inspects the access key of an NFS-e (the national standard): 50 characters, the
// last one a check digit. The issuer is a CPF or a CNPJ, and from July 2026 a CNPJ may hold letters. Parse does not
// check the check digit.
package nfsekey

import (
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// shape is the normalisation of R1 to R3. A letter or digit in the wrong place is R4 (layoutOK).
var shape = &norm.Shape{
	Rule: "nfseKey.R4", SymbolRule: "nfseKey.R2", AlphabetRule: "nfseKey.R1", LengthRule: "nfseKey.R1",
	Separators: " ", Upper: true, Alphabet: check.AlnumUpper, Lengths: []int{50},
}

// Info is the result of GetInfo: the fields of a valid NFS-e access key (nfseKey.R9, R10).
type Info struct {
	MunicipalityCode string `json:"municipalityCode"`
	Environment      string `json:"environment"`
	FederalIdKind    string `json:"federalIdKind"`
	FederalId        string `json:"federalId"`
	Number           string `json:"number"`
	YearMonth        string `json:"yearMonth"`
	Series           string `json:"series"`
	RandomCode       string `json:"randomCode"`
	CheckDigit       string `json:"checkDigit"`
}

// IsValid reports whether v is an NFS-e access key: 50 characters, the layout (R4), the federal identifier (R5) and
// the check digit (R8) right.
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	return ok && layoutOK(c) && federalOK(c) && checkOK(c)
}

// Parse returns the 50-character canonical form (nfseKey.R11). It checks the shape and the federal identifier (R5),
// not the check digit.
func Parse(v string) (string, error) {
	return canonical("nfseKey.parse", v)
}

// GetInfo returns the fields of a valid NFS-e access key. A wrong shape is invalid_input; a wrong check digit is
// invalid_check_digit (nfseKey.R8).
func GetInfo(v string) (Info, error) {
	c, err := canonical("nfseKey.getInfo", v)
	if err != nil {
		return Info{}, err
	}
	if !checkOK(c) {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidCheckDigit, "nfseKey.getInfo", "", "nfseKey.R8", "check digit does not match",
		)
	}
	return Info{
		MunicipalityCode: c[0:7],
		Environment:      c[7:8],
		FederalIdKind:    c[8:9],
		FederalId:        c[9:23],
		Number:           c[23:36],
		YearMonth:        "20" + c[36:38] + "-" + c[38:40],
		Series:           c[40:45],
		RandomCode:       c[45:49],
		CheckDigit:       c[49:50],
	}, nil
}

// canonical is the 50 characters of v. A value of the wrong shape is invalid_input with the rule it breaks: R1 for
// the length, R2 for a symbol, R4 for a letter or digit in the wrong place, R5 for a federal identifier that is wrong.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	if !layoutOK(c) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "nfseKey.R4", "value has the wrong shape")
	}
	if !federalOK(c) {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", "nfseKey.R5", "federal identifier has the wrong shape",
		)
	}
	return c, nil
}

// layoutOK reports whether positions 1-9, 22-40 and 50 are digits (nfseKey.R4). Positions 10-21 and 41-49 are letters
// or digits, which the alphabet already allows.
func layoutOK(c string) bool {
	return norm.Digits(c[:9]) && norm.Digits(c[21:40]) && norm.Digits(c[49:])
}

// federalOK is R5: position 9 is 1 (CPF) or 2 (CNPJ). A CPF has 000 at positions 10-12 and digits at 13-23. A CNPJ
// needs no more check here, its letters and digits are already allowed.
func federalOK(c string) bool {
	switch c[8] {
	case '1':
		return c[9:12] == "000" && norm.Digits(c[12:23])
	case '2':
		return true
	default:
		return false
	}
}

// checkOK reports whether position 50 is the check digit of the first 49 characters (nfseKey.R8).
func checkOK(c string) bool {
	return check.Value(c[49]) == check.KeyCheckDigit(c[:49])
}
