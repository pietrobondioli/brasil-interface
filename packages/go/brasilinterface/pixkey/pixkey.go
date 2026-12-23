// Package pixkey checks Pix keys: phone, e-mail, CPF, CNPJ and random key formats (pixKey.R1 to R9). It checks
// the format only, not the DICT registration. A CPF or CNPJ key has its check digits checked here (DEC-303).
package pixkey

import (
	"regexp"
	"slices"
	"strings"
	"unicode/utf8"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info is the type of a valid key: phone, email, cpf, cnpj or random.
type Info struct {
	Type string `json:"type"`
}

const (
	fnGetInfo = "pixKey.getInfo"
	emailMax  = 77 // pixKey.R3
	cpfLen    = 11
	cnpjLen   = 14
	randomLen = 36
)

var (
	phoneRE  = regexp.MustCompile(`^\+55[1-9]{2}9\d{8}$`)
	emailRE  = regexp.MustCompile(`^[\x21-\x7E]+$`) // DEC-304: printable ASCII, no space; "@" is R9
	cpfRE    = regexp.MustCompile(`^\d{11}$`)
	cnpjRE   = regexp.MustCompile(`^[0-9A-Z]{14}$`)
	randomRE = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
	cpfDV1   = []int{10, 9, 8, 7, 6, 5, 4, 3, 2}
	cpfDV2   = []int{11, 10, 9, 8, 7, 6, 5, 4, 3, 2}
	cnpjDV1  = []int{5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2}
	cnpjDV2  = []int{6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2}
)

// IsValid reports whether v is a Pix key of one of the five types. It never fails.
func IsValid(v string) bool {
	typ, _ := reading(v)
	return typ != ""
}

// GetInfo returns the type of a key that is valid by format. Any other value is invalid_input, with the rule it
// breaks (pixKey.R1 to R6, R9).
func GetInfo(v string) (Info, error) {
	typ, rule := reading(v)
	if typ == "" {
		return Info{}, norm.Fail(brasilinterface.KindInvalidInput, fnGetInfo, "", rule, "the value is not a Pix key")
	}
	return Info{Type: typ}, nil
}

// reading returns the type of a value that passes its format, or "" and the rule it fails.
func reading(v string) (typ, rule string) {
	s, ok := norm.Bounded(v)
	if !ok {
		return "", "pixKey.R1"
	}
	if strings.HasPrefix(s, "+") {
		// pixKey.R2: the DDD must be one of the 67 codes of the table (strict mode, DEC-65).
		if phoneRE.MatchString(s) && isDDD(s[3:5]) {
			return "phone", ""
		}
		return "", "pixKey.R2"
	}
	if strings.Contains(s, "@") {
		return emailReading(s)
	}
	return idReading(s)
}

// emailReading is the reading of a value with one "@" (pixKey.R3, R9).
func emailReading(s string) (typ, rule string) {
	parts := strings.Split(s, "@")
	if len(parts) != 2 || parts[0] == "" || parts[1] == "" {
		return "", "pixKey.R9"
	}
	if emailRE.MatchString(s) && utf8.RuneCountInString(s) <= emailMax {
		return "email", ""
	}
	return "", "pixKey.R3"
}

// idReading is the reading of a value with neither "+" nor "@", by its length (pixKey.R1, R4 to R6).
func idReading(s string) (typ, rule string) {
	switch utf8.RuneCountInString(s) {
	case cpfLen:
		if cpfOK(s) {
			return "cpf", ""
		}
		return "", "pixKey.R4"
	case cnpjLen:
		if cnpjOK(s) {
			return "cnpj", ""
		}
		return "", "pixKey.R5"
	case randomLen:
		if randomRE.MatchString(s) {
			return "random", ""
		}
		return "", "pixKey.R6"
	}
	return "", "pixKey.R1"
}

// cpfOK reports whether 11 digits, not all the same, carry the two check digits of a CPF (pixKey.R4). DEC-303.
func cpfOK(s string) bool {
	return cpfRE.MatchString(s) && !check.AllSame(s) &&
		check.Mod11(check.WeightedSum(s[:9], cpfDV1)) == check.Value(s[9]) &&
		check.Mod11(check.WeightedSum(s[:10], cpfDV2)) == check.Value(s[10])
}

// cnpjOK reports whether 14 characters carry the two check digits of a CNPJ (pixKey.R5). DEC-303.
func cnpjOK(s string) bool {
	return cnpjRE.MatchString(s) &&
		check.Mod11(check.WeightedSum(s[:12], cnpjDV1)) == check.Value(s[12]) &&
		check.Mod11(check.WeightedSum(s[:13], cnpjDV2)) == check.Value(s[13])
}

// isDDD reports whether ddd is one of the area codes of the table (pixKey.R2).
func isDDD(ddd string) bool {
	return slices.ContainsFunc(areaCodes, func(row areaCodesRow) bool { return row.ddd == ddd })
}
