package eval

import (
	"errors"
	"math"
	"strconv"
	"strings"
)

// The argument readers return a plain error, never a library error: a bad argument type is a crash, because
// Go has no such case in conformance (C-NORM-1, C-ERR-6). An option of the wrong JSON type is invalid_argument
// naming the option, like an undeclared key.

// argString is argument i, which must be a string.
func argString(a []any, i int) (string, error) {
	if i >= len(a) {
		return "", errors.New("missing argument")
	}
	s, ok := a[i].(string)
	if !ok {
		return "", errors.New("argument is not a string")
	}
	return s, nil
}

// argInt is argument i, which must be a whole number. JSON numbers arrive as float64. A whole number beyond the
// int64 range is saturated to its end, so the library's own range rule answers (DEC-336).
func argInt(a []any, i int) (int64, error) {
	if i >= len(a) {
		return 0, errors.New("missing argument")
	}
	f, ok := a[i].(float64)
	if !ok || f != math.Trunc(f) {
		return 0, errors.New("argument is not a whole number")
	}
	switch {
	case f >= math.MaxInt64:
		return math.MaxInt64, nil
	case f <= math.MinInt64:
		return math.MinInt64, nil
	}
	return int64(f), nil
}

// argUF is argument i, the UF code. A value that is not text breaks rule: the rule of a UF that is not one of the 27
// codes, C-NORM-9, or the domain's own (state.R5). The UF is not text in a conformance case only as a probe.
func argUF(a []any, i int, rule string) (string, error) {
	s, err := argString(a, i)
	if err != nil && i < len(a) {
		return "", invalidArgError{field: "uf", rule: rule, message: "uf is not a string"}
	}
	return s, err
}

// unknownField is the key that encoding/json refused as undeclared. The package has no typed error for it, so its
// message is read: the key is quoted there.
func unknownField(err error) string {
	key, _ := strconv.Unquote(strings.TrimPrefix(err.Error(), "json: unknown field "))
	return key
}

// optionText is the text of the option at key. An absent or null option is not given (DEC-334): ok is false.
// A value that is not text is refused with rule.
func optionText(o map[string]any, key, rule string) (s string, ok bool, err error) {
	v := o[key]
	if v == nil {
		return "", false, nil
	}
	s, ok = v.(string)
	if !ok {
		return "", false, invalidArgError{field: key, rule: rule, message: "option is not a string"}
	}
	return s, true, nil
}

// boolOpts is the boolean option at key as one functional option. An absent or null key gives no option, so
// the default applies.
func boolOpts[T any](o map[string]any, key string, with func(bool) T) ([]T, error) {
	v := o[key]
	if v == nil {
		return nil, nil
	}
	b, ok := v.(bool)
	if !ok {
		return nil, invalidArgError{field: key, rule: ruleOptionValue, message: "option is not a bool"}
	}
	return []T{with(b)}, nil
}

// stringOpts is the string option at key as one functional option. An absent or null key gives no option.
func stringOpts[T any](o map[string]any, key string, with func(string) T) ([]T, error) {
	s, ok, err := optionText(o, key, ruleOptionValue)
	if !ok {
		return nil, err
	}
	return []T{with(s)}, nil
}

// ufOpts is the uf option as one functional option. A value that is not text is C-NORM-9 (see argUF).
func ufOpts[T any](o map[string]any, with func(string) T) ([]T, error) {
	s, ok, err := optionText(o, "uf", ruleUF)
	if !ok {
		return nil, err
	}
	return []T{with(s)}, nil
}

// enumOpts is the enum option at key, mapped through values to its typed constant. A string outside
// values cannot be a typed constant: those cases are bad-option-value and n/a for Go, so it is a crash.
func enumOpts[E comparable, T any](o map[string]any, key string, values map[string]E, with func(E) T) ([]T, error) {
	s, ok, err := optionText(o, key, ruleOptionValue)
	if !ok {
		return nil, err
	}
	e, ok := values[s]
	if !ok {
		return nil, invalidArgError{field: key, rule: ruleOptionValue, message: "option is not one of the values"}
	}
	return []T{with(e)}, nil
}
