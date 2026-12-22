package eval

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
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

// argInt is argument i, which must be a whole number. JSON numbers arrive as float64.
func argInt(a []any, i int) (int64, error) {
	if i >= len(a) {
		return 0, errors.New("missing argument")
	}
	f, ok := a[i].(float64)
	if !ok || f != math.Trunc(f) || math.Abs(f) > 1<<53 {
		return 0, errors.New("argument is not a whole number")
	}
	return int64(f), nil
}

// argRecord is argument i as a record of type T: JSON with the spec's key names, and no unknown key.
func argRecord[T any](a []any, i int) (T, error) {
	var v T
	if i >= len(a) {
		return v, errors.New("missing argument")
	}
	b, _ := json.Marshal(a[i]) // a[i] came from JSON, so it always marshals
	dec := json.NewDecoder(bytes.NewReader(b))
	dec.DisallowUnknownFields()
	if err := dec.Decode(&v); err != nil {
		if key, ok := unknownField(err); ok {
			return v, invalidArgError{field: key, rule: ruleUnknownOption, message: "unknown field"}
		}
		return v, fmt.Errorf("argument: %w", err)
	}
	return v, nil
}

// unknownField is the key that encoding/json refused as undeclared, when err is that refusal. The package has no
// typed error for it, so its message is read: the key is quoted there with %q.
func unknownField(err error) (string, bool) {
	rest, ok := strings.CutPrefix(err.Error(), "json: unknown field ")
	if !ok {
		return "", false
	}
	key, uerr := strconv.Unquote(rest)
	return key, uerr == nil
}

// boolOpts is the boolean option at key as one functional option. An absent key gives no option, so
// the default applies.
func boolOpts[T any](o map[string]any, key string, with func(bool) T) ([]T, error) {
	v, ok := o[key]
	if !ok {
		return nil, nil
	}
	b, ok := v.(bool)
	if !ok {
		return nil, invalidArgError{field: key, rule: ruleOptionValue, message: "option is not a bool"}
	}
	return []T{with(b)}, nil
}

// stringOpts is the string option at key as one functional option. An absent key gives no option.
func stringOpts[T any](o map[string]any, key string, with func(string) T) ([]T, error) {
	v, ok := o[key]
	if !ok {
		return nil, nil
	}
	s, ok := v.(string)
	if !ok {
		return nil, invalidArgError{field: key, rule: ruleOptionValue, message: "option is not a string"}
	}
	return []T{with(s)}, nil
}

// enumOpts is the enum option at key, mapped through values to its typed constant. A string outside
// values cannot be a typed constant: those cases are bad-option-value and n/a for Go, so it is a crash.
func enumOpts[E comparable, T any](o map[string]any, key string, values map[string]E, with func(E) T) ([]T, error) {
	v, ok := o[key]
	if !ok {
		return nil, nil
	}
	s, ok := v.(string)
	if !ok {
		return nil, invalidArgError{field: key, rule: ruleOptionValue, message: "option is not a string"}
	}
	e, ok := values[s]
	if !ok {
		return nil, fmt.Errorf("option %s has an unknown value", key)
	}
	return []T{with(e)}, nil
}
