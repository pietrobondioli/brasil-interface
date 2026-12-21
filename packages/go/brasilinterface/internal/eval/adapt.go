package eval

import (
	"errors"
	"fmt"
)

// argString is the first argument, which must be a string. Any other JSON type is a crash: numbers are
// dynamic-only cases (C-NORM-1), which Go does not run.
func argString(a []any) (string, error) {
	if len(a) == 0 {
		return "", errors.New("missing argument")
	}
	s, ok := a[0].(string)
	if !ok {
		return "", errors.New("argument is not a string")
	}
	return s, nil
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
		return nil, fmt.Errorf("option %s is not a bool", key)
	}
	return []T{with(b)}, nil
}

// enumOpts is the enum option at key, mapped through values to its typed constant. A string outside
// values cannot be a typed constant: those cases are bad-option-value and n/a for Go.
func enumOpts[E comparable, T any](o map[string]any, key string, values map[string]E, with func(E) T) ([]T, error) {
	v, ok := o[key]
	if !ok {
		return nil, nil
	}
	s, isString := v.(string)
	e, known := values[s]
	if !isString || !known {
		return nil, fmt.Errorf("option %s has an unknown value", key)
	}
	return []T{with(e)}, nil
}
