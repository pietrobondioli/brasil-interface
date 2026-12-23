// Package suframa validates, formats and parses the SUFRAMA registration, a 9-digit number whose last digit is a check
// digit (suframa.R1 to suframa.R8). Generate returns test data only.
package suframa

import (
	"crypto/rand"
	"io"
	"strconv"
	"strings"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

var shape = &norm.Shape{
	Rule: "suframa.R1", OtherRule: "suframa.R2", LetterRule: "suframa.R1",
	Alphabet: check.Decimal, Lengths: []int{8, 9},
}

var weights = []int{9, 8, 7, 6, 5, 4, 3, 2}

// IsValid reports whether v is a SUFRAMA registration: 8 or 9 digits after normalisation (suframa.R1), no 00 prefix
// (suframa.R4), and the check digit right (suframa.R5). An 8-digit value is read as 9 digits (suframa.R3).
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return false
	}
	n := nine(c)
	return !strings.HasPrefix(n, "00") && n[8:] == checkDigit(n[:8])
}

// Format returns the 9-digit canonical form (suframa.R3). It checks the shape and the 00 prefix (suframa.R4, suframa.R7).
func Format(v string) (string, error) {
	return canonical("suframa.format", v)
}

// Parse returns the 9-digit canonical form (suframa.R3). It checks the shape and the 00 prefix (suframa.R4, suframa.R7).
func Parse(v string) (string, error) {
	return canonical("suframa.parse", v)
}

// Generate returns a random value that passes IsValid (suframa.R8). Test data only.
func Generate() string {
	return generateWith(rand.Reader)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader) string {
	body := check.Chars(r, 8, check.Decimal)
	for strings.HasPrefix(body, "00") {
		body = check.Chars(r, 8, check.Decimal)
	}
	return body + checkDigit(body)
}

// canonical is the 9-digit form of v. A value of the wrong shape is invalid_input, with the rule it breaks; so is a
// value that starts with 00 (suframa.R4).
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	n := nine(c)
	if strings.HasPrefix(n, "00") {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "suframa.R4", "value starts with 00")
	}
	return n, nil
}

// nine is the 9-digit form: an 8-digit value gets one 0 on the left (suframa.R3).
func nine(c string) string {
	if len(c) == 8 {
		return "0" + c
	}
	return c
}

// checkDigit is the check digit of the first 8 digits (suframa.R5).
func checkDigit(body string) string {
	return strconv.Itoa(check.Mod11(check.WeightedSum(body, weights)))
}
