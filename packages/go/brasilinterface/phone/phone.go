// Package phone validates, formats and generates Brazilian phone numbers under the Anatel numbering plan: a
// 2-digit DDD and a fixed (8 digits) or mobile (9 digits) subscriber number. Generate returns test data only:
// it can belong to a real person.
package phone

import (
	"crypto/rand"
	"io"
	"maps"
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const (
	fnFormat = "phone.format"
	fnParse  = "phone.parse"
	fnRemove = "phone.removeInternationalDialingCode"
)

// Separators are ( ) - and space (C-NORM-3). A + is never one: it is accepted only as the +55 of phone.R9.
var shape = &norm.Shape{Rule: "phone.R1", Separators: "()- ", Alphabet: check.Decimal, Lengths: []int{10, 11}}

// ddds are the 67 DDD codes in ascending order, so a draw by index is uniform.
var ddds = slices.Sorted(maps.Keys(areaCodes))

// services are the series of CNG service numbers (phone.R15).
var services = []string{"300", "303", "500", "800", "900"}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// WithFormatted returns the masked form DD 9NNNN-NNNN instead of the 11 digits (phone.R12).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// IsValid reports whether v is a valid phone number: a DDD from the table and a subscriber of the right shape
// (phone.R1 to phone.R6, phone.R8). It never fails because of the value; a bad value gives false.
func IsValid(v string) bool {
	_, ok := digits(v)
	return ok
}

// IsValidLandline reports whether v is a valid fixed number: IsValid with 10 digits (phone.R13).
func IsValidLandline(v string) bool {
	s, ok := digits(v)
	return ok && len(s) == 10
}

// IsValidMobile reports whether v is a valid mobile number: IsValid with 11 digits (phone.R14).
func IsValidMobile(v string) bool {
	s, ok := digits(v)
	return ok && len(s) == 11
}

// IsValidService reports whether v is a CNG service number: 10 digits after trim and separators, in series 300,
// 303, 500, 800 or 900 (phone.R15). There is no DDD check, and a 3-digit utility code is not one (phone.R16).
func IsValidService(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && len(s) == 10 && slices.Contains(services, s[:3])
}

// Format returns DD NNNN-NNNN (fixed) or DD NNNNN-NNNN (mobile). It checks the shape and the subscriber rule,
// not the DDD (phone.R10). It returns invalid_input otherwise.
func Format(v string) (string, error) {
	s, err := shapeOK(fnFormat, v)
	if err != nil {
		return "", err
	}
	return mask(s), nil
}

// Parse returns the canonical form (digits only, DDD and subscriber) of a value that passes the shape and
// subscriber checks of Format, without the DDD check (phone.R11). It returns invalid_input otherwise.
func Parse(v string) (string, error) {
	return shapeOK(fnParse, v)
}

// RemoveInternationalDialingCode removes a leading +55 and the blanks after it (phone.R9). Any other value comes
// back trimmed and unchanged. It returns invalid_input for an empty value, or one with nothing after +55.
func RemoveInternationalDialingCode(v string) (string, error) {
	t, ok := norm.Bounded(v)
	if !ok || t == "" {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fnRemove, "", "phone.R9", "value is empty or too long")
	}
	if !strings.HasPrefix(t, "+55") {
		return t, nil
	}
	rest := norm.Trim(t[len("+55"):])
	if rest == "" {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fnRemove, "", "phone.R9", "nothing after +55")
	}
	return rest, nil
}

// Generate returns a random valid mobile number: a DDD from the table and a subscriber starting with 9
// (phone.R12). It is canonical unless WithFormatted(true). Test data only.
func Generate(opts ...GenerateOption) string {
	return generateWith(rand.Reader, opts...)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader, opts ...GenerateOption) string {
	o := norm.Options(opts)
	s := pickDDD(r) + "9" + check.Chars(r, 8, check.Decimal)
	if o.formatted {
		return mask(s)
	}
	return s
}

// pickDDD draws one DDD uniformly: two digits give 00 to 99, and a draw of 67 or more is redrawn.
func pickDDD(r io.Reader) string {
	for {
		d := check.Chars(r, 2, check.Decimal)
		if n := int(d[0]-'0')*10 + int(d[1]-'0'); n < len(ddds) {
			return ddds[n]
		}
	}
}

// canonical is the canonical form of v, or invalid_input naming phone.R2 for a + and phone.R1 for any other
// shape error.
func canonical(fn, v string) (string, error) {
	s, ok := norm.Canonical(v, shape)
	if ok {
		return s, nil
	}
	rule := "phone.R1"
	if b, ok := norm.Bounded(v); ok && strings.Contains(b, "+") {
		rule = "phone.R2"
	}
	return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value has the wrong shape")
}

// shapeOK is the canonical form of v when it passes the shape and the subscriber rule, or invalid_input for fn
// otherwise. It does not check the DDD (phone.R10).
func shapeOK(fn, v string) (string, error) {
	s, err := canonical(fn, v)
	if err != nil {
		return "", err
	}
	if !subscriberOK(s) {
		rule := "phone.R5"
		if len(s) == 11 {
			rule = "phone.R4"
		}
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "subscriber shape is wrong")
	}
	return s, nil
}

// digits is the canonical form of v when v is a valid phone number: a DDD from the table and a subscriber of the
// right shape.
func digits(v string) (string, bool) {
	s, ok := norm.Canonical(v, shape)
	if !ok {
		return "", false
	}
	_, known := areaCodes[s[:2]]
	return s, known && subscriberOK(s)
}

// subscriberOK is the subscriber rule: 9 digits starting 7, 8 or 9 (phone.R4), or 8 digits starting 2 to 6
// (phone.R5). s is canonical, so it is 10 or 11 digits.
func subscriberOK(s string) bool {
	if len(s) == 11 {
		return strings.IndexByte("789", s[2]) >= 0
	}
	return s[2] >= '2' && s[2] <= '6'
}

// mask is the display form: DD NNNN-NNNN for a fixed number, DD NNNNN-NNNN for a mobile one (phone.R10).
func mask(s string) string {
	if len(s) == 10 {
		return check.Mask("dd dddd-dddd", s)
	}
	return check.Mask("dd ddddd-dddd", s)
}
