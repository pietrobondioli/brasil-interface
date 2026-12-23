// Package licenseplate validates, formats, generates and converts vehicle plates (PIV): 7 characters, in the
// Mercosul form LLLNLNN or the old form LLLNNNN. A plate has no check digit. Generate returns test data only.
package licenseplate

import (
	"crypto/rand"
	"io"
	"strings"
	"unicode"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

var plateChars = letters + check.Decimal

// ruleLength is the rule of a value whose length is not 7 (licensePlate.R1).
const ruleLength = "licensePlate.R1"

var shape = &norm.Shape{
	Rule: ruleLength, Separators: "- ", Upper: true, Alphabet: check.AlnumUpper, Lengths: []int{7},
}

// PlateFormat is one of the two plate formats (licensePlate.R4, R5). Its zero value is not a format: Generate
// reads it as the default, PlateFormatMercosul.
type PlateFormat struct {
	name    string
	pattern string // L is a letter, N a digit
	mask    string // the display mask, for check.Mask
}

// The values of PlateFormat. The Mercosul mask is this library's choice; the old mask is the spelling in
// Art. 2 §3 of Res. CONTRAN 969/2022 (licensePlate.R8).
var (
	PlateFormatMercosul = PlateFormat{"mercosul", "LLLNLNN", "ddddddd"}
	PlateFormatLegacy   = PlateFormat{"legacy", "LLLNNNN", "ddd-dddd"}
)

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted   bool
	plateFormat PlateFormat
}

// WithFormatted returns the masked form instead of the canonical one (licensePlate.R13).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// WithPlateFormat sets the format of the generated plate: PlateFormatMercosul (the default) or PlateFormatLegacy.
func WithPlateFormat(f PlateFormat) GenerateOption {
	return func(o *generateOptions) { o.plateFormat = f }
}

// FormatInfo is the result of GetFormat: the format name, "mercosul" or "legacy" (licensePlate.R9).
type FormatInfo struct {
	Format string `json:"format"`
}

// IsValid reports whether v is a plate in the Mercosul or the old format (licensePlate.R1 to R7).
func IsValid(v string) bool {
	_, _, err := plate("licensePlate.isValid", v)
	return err == nil
}

// Format returns the mask of the plate's format: AAA-1111 for the old one, AAA1A11 for Mercosul. It checks
// the shape first (licensePlate.R8).
func Format(v string) (string, error) {
	c, f, err := plate("licensePlate.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(f.mask, c), nil
}

// GetFormat returns the format of a plate, "mercosul" or "legacy" (licensePlate.R9).
func GetFormat(v string) (FormatInfo, error) {
	_, f, err := plate("licensePlate.getFormat", v)
	if err != nil {
		return FormatInfo{}, err
	}
	return FormatInfo{Format: f.name}, nil
}

// ConvertToMercosul returns the Mercosul form of a plate. An old plate gets the letter for its second digit, by
// the map 0 to A ... 9 to J (licensePlate.R10). A Mercosul plate comes back unchanged (R11). Anything else is
// invalid_input (R12).
func ConvertToMercosul(v string) (string, error) {
	c, f, err := plate("licensePlate.convertToMercosul", v)
	if err != nil {
		return "", err
	}
	if f != PlateFormatLegacy {
		return c, nil
	}
	b := []byte(c)
	b[4] = letters[b[4]-'0']
	return string(b), nil
}

// Parse returns the canonical form of a plate valid under licensePlate.R6: 7 characters, uppercase, no mask
// (licensePlate.R14). Any other value is invalid_input.
func Parse(v string) (string, error) {
	c, _, err := plate("licensePlate.parse", v)
	return c, err
}

// Generate returns a random valid plate, canonical unless WithFormatted(true). Test data only (licensePlate.R13).
func Generate(opts ...GenerateOption) string {
	return generateWith(rand.Reader, opts...)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader, opts ...GenerateOption) string {
	o := norm.Options(opts)
	f := o.plateFormat
	if f == (PlateFormat{}) {
		f = PlateFormatMercosul
	}
	s := draw(r, f.pattern)
	if o.formatted {
		return check.Mask(f.mask, s)
	}
	return s
}

// wrongShapeRule is the rule a value of the wrong shape breaks, in the order of the ts brokenRule: a symbol anywhere
// (licensePlate.R2), then a character outside A-Z and 0-9 (licensePlate.R3), then the length (licensePlate.R1). The
// shared norm.Reason names the first offending character instead, so the order is checked here.
func wrongShapeRule(v string) string {
	t, ok := norm.Bounded(v)
	if !ok {
		return ruleLength
	}
	bare := foldPlate(t)
	switch {
	case strings.ContainsFunc(bare, isSymbol):
		return "licensePlate.R2"
	case strings.ContainsFunc(bare, isOutsidePlate):
		return "licensePlate.R3"
	}
	return ruleLength
}

// foldPlate drops the separators of t and folds ASCII a-z to upper case, as the shape does.
func foldPlate(t string) string {
	return strings.Map(func(r rune) rune {
		switch {
		case r == '-' || r == ' ':
			return -1
		case r >= 'a' && r <= 'z':
			return r - ('a' - 'A')
		}
		return r
	}, t)
}

// isSymbol reports whether r is neither a letter nor a digit.
func isSymbol(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) }

// isOutsidePlate reports whether r is not one of A-Z and 0-9.
func isOutsidePlate(r rune) bool { return !strings.ContainsRune(plateChars, r) }

// plate is the canonical form of v and its format. When v is not a plate, the error is invalid_input for fn, with
// the rule v breaks: R1 to R3 for the shape, R4 when the letters and digits are not in either layout.
func plate(fn, v string) (string, PlateFormat, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", PlateFormat{}, norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", wrongShapeRule(v), "value has the wrong shape",
		)
	}
	f, ok := formatOf(c)
	if !ok {
		return "", PlateFormat{}, norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", "licensePlate.R4", "value is neither format",
		)
	}
	return c, f, nil
}

// formatOf is the format c, a canonical plate, matches: Mercosul (R4) first, then the old one (R5).
func formatOf(c string) (PlateFormat, bool) {
	for _, f := range []PlateFormat{PlateFormatMercosul, PlateFormatLegacy} {
		if matches(c, f.pattern) {
			return f, true
		}
	}
	return PlateFormat{}, false
}

// matches reports whether c, which has the length of pattern, has a letter where pattern has L and a digit where
// it has N.
func matches(c, pattern string) bool {
	for i := range len(pattern) {
		if strings.IndexByte(classOf(pattern[i]), c[i]) < 0 {
			return false
		}
	}
	return true
}

// draw returns one uniform character for each slot of pattern.
func draw(r io.Reader, pattern string) string {
	out := make([]byte, 0, len(pattern))
	for i := range len(pattern) {
		out = append(out, check.Chars(r, 1, classOf(pattern[i]))...)
	}
	return string(out)
}

// classOf is the alphabet of one pattern slot: letters for L, digits for N.
func classOf(slot byte) string {
	if slot == 'L' {
		return letters
	}
	return check.Decimal
}
