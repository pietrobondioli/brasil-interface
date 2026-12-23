// Package jsonnum reads the JSON numbers of the BCB services as text (bcbPtax.R4, bcbFocus.R3, brasilApi.R18).
package jsonnum

import (
	"regexp"
	"strconv"
	"strings"
)

// maxCount is 2^53 - 1, the largest count (bcbFocus.R3).
const maxCount = 1<<53 - 1

var (
	decimalForm = regexp.MustCompile(`^-?\d+(\.\d+)?$`)
	digits      = regexp.MustCompile(`^\d+$`)
)

// Short is a JSON number as short decimal text, with no exponent: 13.50 is 13.5 and 13.0 is 13. ok is false for an
// exponent and for anything that is not a number.
func Short(raw []byte) (text string, ok bool) {
	if !decimalForm.Match(raw) {
		return "", false
	}
	text = string(raw)
	if !strings.Contains(text, ".") {
		return text, true
	}
	return strings.TrimRight(strings.TrimRight(text, "0"), "."), true
}

// Count is a count (bcbFocus.R3): a whole number from 0 to 2^53 - 1, read from its short text, so 118.0 is 118.
func Count(raw []byte) (int64, bool) {
	text, ok := Short(raw)
	if !ok || !digits.MatchString(text) {
		return 0, false
	}
	n, err := strconv.ParseInt(text, 10, 64)
	return n, err == nil && n <= maxCount
}
