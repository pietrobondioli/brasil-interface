// Package rg validates, formats, parses and generates the state registration (RG) of a UF. SP, RJ and MG have a shape
// and a check digit (rg.R2 to R7); every other UF is checked for shape only (rg.R8). Generate returns test data only:
// a generated value can belong to a real person (rg.R10).
package rg

import (
	"crypto/rand"
	"io"
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// The shape of each UF. Separators are `.`, `-` and space only: a slash is not one (rg.R1).
const separators = " .-"

var (
	spShape = &norm.Shape{
		Rule: "rg.R2", Separators: separators, Upper: true, Alphabet: check.Decimal + "X", Lengths: []int{9},
	}
	rjShape = &norm.Shape{
		Rule: "rg.R4", Separators: separators, Upper: true, Alphabet: check.Decimal, Lengths: []int{8},
	}
	mgShape = &norm.Shape{
		Rule: "rg.R6", Separators: separators, Upper: true, Alphabet: "M" + check.Decimal, Lengths: []int{8, 9},
	}
	otherShape = &norm.Shape{
		Rule: "rg.R8", Separators: separators, Upper: true, Alphabet: check.AlnumUpper, AnyLength: true,
	}
)

// checkedUFs are the UFs with a check digit. Generate picks among them when no UF is given (rg.R10).
var checkedUFs = []string{"SP", "RJ", "MG"}

var (
	spWeights = []int{2, 3, 4, 5, 6, 7, 8, 9}
	rjWeights = []int{2, 1, 2, 1, 2, 1, 2}
)

// IsValidOption configures IsValid.
type IsValidOption func(*isValidOptions)

type isValidOptions struct {
	noCheckDigit bool
}

// WithCheckDigit sets whether IsValid checks the check digit (rg.R9). It is on by default (DEC-101).
func WithCheckDigit(on bool) IsValidOption {
	return func(o *isValidOptions) { o.noCheckDigit = !on }
}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	uf        *string
	formatted bool
}

// WithUf sets the UF to generate: SP, RJ or MG (rg.R10). Without it, one of the three is picked at random.
func WithUf(uf string) GenerateOption {
	return func(o *generateOptions) { o.uf = &uf }
}

// WithFormatted returns the masked form instead of the canonical one (rg.R10).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// IsValid reports whether value is a valid registration of uf: its shape, and the check digit unless WithCheckDigit
// (false) is passed. A bad value is false. The UF is checked first (rg.R1), then a UF without a check digit rule is
// unsupported when the check digit is on (rg.R9).
func IsValid(value, uf string, opts ...IsValidOption) (bool, error) {
	const fn = "rg.isValid"
	o := norm.Options(opts)
	code, err := ufCode(fn, uf)
	if err != nil {
		return false, err
	}
	checkDigit := !o.noCheckDigit
	if checkDigit && !slices.Contains(checkedUFs, code) {
		return false, norm.Fail(brasilinterface.KindUnsupported, fn, "", "rg.R9", "uf has no check digit rule")
	}
	c, ok := normal(code, value)
	return ok && (!checkDigit || checkOK(code, c)), nil
}

// Format returns the display form of value for uf: dd.ddd.ddd-d for SP, d.ddd.ddd-d for RJ, and the canonical value
// for MG and the other UFs. It checks the UF, then the shape only (rg.R2, R4, R6, R8).
func Format(value, uf string) (string, error) {
	code, c, err := normalise("rg.format", value, uf)
	if err != nil {
		return "", err
	}
	return display(code, c), nil
}

// Parse returns the canonical value for uf: no separators, upper case, and the M of MG. It checks the UF, then the
// shape only (rg.R2, R4, R6, R8).
func Parse(value, uf string) (string, error) {
	_, c, err := normalise("rg.parse", value, uf)
	return c, err
}

// Generate returns a random value of SP, RJ or MG, canonical unless WithFormatted(true). Test data only (rg.R10).
func Generate(opts ...GenerateOption) (string, error) {
	return generateWith(rand.Reader, opts...)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader, opts ...GenerateOption) (string, error) {
	o := norm.Options(opts)
	code, err := generateUF(r, o.uf)
	if err != nil {
		return "", err
	}
	s := draw(r, code)
	if o.formatted {
		return display(code, s), nil
	}
	return s, nil
}

// generateUF is the UF of a generated value: the one WithUf gives, which must have a check digit, or else one of
// SP, RJ and MG, drawn uniformly.
func generateUF(r io.Reader, uf *string) (string, error) {
	if uf == nil {
		return checkedUFs[check.Chars(r, 1, "012")[0]-'0'], nil
	}
	code, err := ufCode("rg.generate", *uf)
	if err != nil {
		return "", err
	}
	if !slices.Contains(checkedUFs, code) {
		return "", norm.Fail(brasilinterface.KindUnsupported, "rg.generate", "", "rg.R10", "uf has no check digit rule")
	}
	return code, nil
}

// draw is a random canonical value of code: its digits and its check digit.
func draw(r io.Reader, code string) string {
	switch code {
	case "SP":
		d := check.Chars(r, 8, check.Decimal)
		return d + string(spCheck(d))
	case "RJ":
		d := check.Chars(r, 7, check.Decimal)
		return d + string(rjCheck(d))
	default:
		d := check.Chars(r, 7, check.Decimal)
		return "M" + d + string(rjCheck(d))
	}
}

// ufCode is the code of uf. A UF that is not one of the 27 codes is invalid_argument with rule rg.R1.
func ufCode(fn, uf string) (string, error) {
	code, err := norm.UF(fn, uf)
	if err != nil {
		return "", norm.Fail(brasilinterface.KindInvalidArgument, fn, "uf", "rg.R1", "uf is not one of the 27 codes")
	}
	return code, nil
}

// normalise is the code of uf and the canonical value of value. The UF comes first (C-SIG-12).
func normalise(fn, value, uf string) (code, c string, err error) {
	code, err = ufCode(fn, uf)
	if err != nil {
		return "", "", err
	}
	c, ok := normal(code, value)
	if !ok {
		return "", "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", shapeOf(code).Rule, "value has the wrong shape",
		)
	}
	return code, c, nil
}

// normal is value in the canonical form of its UF, or false when its shape is wrong.
func normal(code, value string) (string, bool) {
	c, ok := norm.Canonical(value, shapeOf(code))
	if !ok {
		return "", false
	}
	switch code {
	case "SP":
		if !norm.Digits(c[:8]) {
			return "", false
		}
		return c, true
	case "MG":
		n := strings.TrimPrefix(c, "M")
		if len(n) != 8 || !norm.Digits(n) {
			return "", false
		}
		return "M" + n, true
	default:
		return c, true
	}
}

// shapeOf is the shape of code: its own for SP, RJ and MG, and the shape of every other UF.
func shapeOf(code string) *norm.Shape {
	switch code {
	case "SP":
		return spShape
	case "RJ":
		return rjShape
	case "MG":
		return mgShape
	default:
		return otherShape
	}
}

// checkOK reports whether the check digit of the canonical value c is right. Only SP, RJ and MG have one.
func checkOK(code, c string) bool {
	switch code {
	case "SP":
		return c[8] == spCheck(c[:8])
	case "RJ":
		return c[7] == rjCheck(c[:7])
	default:
		return c[8] == rjCheck(c[1:8])
	}
}

// spCheck is the SP check character of eight digits: 11 minus their weighted sum mod 11, where a remainder of 0
// gives 0 and a remainder of 1 gives X (rg.R3).
func spCheck(d string) byte {
	return (check.Decimal + "X")[(11-check.WeightedSum(d, spWeights)%11)%11]
}

// rjCheck is the RJ and MG check digit of seven digits (rg.R5, R7). A product of ten or more counts its two digits.
func rjCheck(d string) byte {
	s := 0
	for i, w := range rjWeights {
		p := check.Value(d[i]) * w
		s += p/10 + p%10
	}
	return check.Decimal[(10-s%10)%10]
}

// display is the display form of the canonical value c for code: a mask for SP and RJ, c itself otherwise.
func display(code, c string) string {
	switch code {
	case "SP":
		return check.Mask("dd.ddd.ddd-d", c)
	case "RJ":
		return check.Mask("d.ddd.ddd-d", c)
	default:
		return c
	}
}
