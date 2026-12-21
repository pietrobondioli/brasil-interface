package eval

import (
	"errors"
	"fmt"
	"math"
	"time"

	apis "github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

// The argument readers return a plain error, never an apis error: a bad argument type is a crash, because Go
// has no such case in conformance (C-NORM-1, C-ERR-6).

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

// clientOpts are the client options of call fn.
func clientOpts(fn string, o map[string]any) ([]apis.Option, error) {
	var opts []apis.Option
	for key, v := range o {
		opt, err := clientOpt(fn, key, v)
		if err != nil {
			return nil, err
		}
		opts = append(opts, opt)
	}
	return opts, nil
}

// clientOpt is one client option as an apis option: baseUrl and userAgent are strings, timeout a number of
// seconds (C-NET-2). A key that is none of the three is invalid_argument, raised before any request.
func clientOpt(fn, key string, v any) (apis.Option, error) {
	switch key {
	case "baseUrl":
		return stringOpt(key, v, apis.WithBaseUrl)
	case "userAgent":
		return stringOpt(key, v, apis.WithUserAgent)
	case "timeout":
		secs, ok := v.(float64)
		if !ok {
			return nil, errors.New("option timeout is not a number")
		}
		return apis.WithTimeout(seconds(secs)), nil
	default:
		return nil, client.Refuse(fn, client.KindInvalidArgument, key, "unknown option")
	}
}

// stringOpt is the string option key as an apis option built by with.
func stringOpt(key string, v any, with func(string) apis.Option) (apis.Option, error) {
	s, ok := v.(string)
	if !ok {
		return nil, fmt.Errorf("option %s is not a string", key)
	}
	return with(s), nil
}

// seconds is a timeout in seconds as a duration, cut to the range 0 to a year. A timeout of 0 or less is refused
// by the client.
func seconds(s float64) time.Duration {
	const year = 365 * 24 * 60 * 60
	return time.Duration(min(max(s, 0), year) * float64(time.Second))
}
