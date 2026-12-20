package main

import (
	"errors"
	"fmt"
)

// argString is the string argument at i. Any other JSON type is a crash: numbers are dynamic-only
// cases (C-NORM-1), which Go does not run.
func argString(a []any, i int) (string, error) {
	if i >= len(a) {
		return "", errors.New("missing argument")
	}
	s, ok := a[i].(string)
	if !ok {
		return "", fmt.Errorf("argument %d is not a string", i)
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
	s, _ := v.(string)
	e, ok := values[s]
	if !ok {
		return nil, fmt.Errorf("option %s has an unknown value", key)
	}
	return []T{with(e)}, nil
}
