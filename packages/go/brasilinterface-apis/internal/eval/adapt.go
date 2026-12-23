package eval

import (
	"errors"
	"math"
	"time"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/cep"
)

// The argument readers return a plain error, never an apis error: a bad argument type is a crash, because Go
// has no such case in conformance (C-NORM-1, C-ERR-6). An option of the wrong JSON type is invalid_argument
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

// argUF is argument i, the UF code. A value that is not text breaks rule (C-NORM-9).
func argUF(a []any, i int, rule string) (string, error) {
	s, err := argString(a, i)
	if err != nil && i < len(a) {
		return "", invalidArgError{field: "uf", rule: rule, message: "uf is not a string"}
	}
	return s, err
}

// clientOpts are the client options of a call. The keys were checked against optionKeys before the call. A null
// value is not given (DEC-334).
func clientOpts(o map[string]any) ([]apis.Option, error) {
	var opts []apis.Option
	for key, v := range o {
		if v == nil {
			continue
		}
		opt, err := clientOpt(key, v)
		if err != nil {
			return nil, err
		}
		opts = append(opts, opt)
	}
	return opts, nil
}

// cepOpts are the options of cep.getAddressInfo: its provider, and the client options.
func cepOpts(o map[string]any) ([]cep.GetAddressInfoOption, error) {
	var opts []cep.GetAddressInfoOption
	for key, v := range o {
		if v == nil {
			continue
		}
		opt, err := cepOpt(key, v)
		if err != nil {
			return nil, err
		}
		opts = append(opts, opt)
	}
	return opts, nil
}

// cepOpt is one option of cep.getAddressInfo: the provider, or a client option.
func cepOpt(key string, v any) (cep.GetAddressInfoOption, error) {
	if key != providerKey {
		return clientOpt(key, v)
	}
	s, ok := v.(string)
	if !ok {
		return nil, invalidArgError{field: key, rule: optionRule, message: "option is not a string"}
	}
	p, ok := providers[s]
	if !ok {
		return nil, invalidArgError{field: key, rule: optionRule, message: "option is not a provider"}
	}
	return cep.WithProvider(p), nil
}

// providers are the providers of cep.getAddressInfo by their spec names.
var providers = map[string]cep.Provider{"viaCep": cep.ProviderViaCep, "brasilApi": cep.ProviderBrasilAPI}

// The keys of the options that are not timeouts, and the rule an option of the wrong type breaks. Named here, so
// goconst does not count them as repeated text.
const (
	baseURLKey   = "baseUrl"
	userAgentKey = "userAgent"
	providerKey  = "provider"
	optionRule   = "C-OPT-2"
)

// clientOpt is one option as an apis option: baseUrl and userAgent are strings, timeout a number of seconds
// (C-NET-2). The default is timeout, the one other client option (C-NET-5).
func clientOpt(key string, v any) (apis.Option, error) {
	switch key {
	case baseURLKey:
		return stringOpt(key, v, apis.WithBaseUrl)
	case userAgentKey:
		return stringOpt(key, v, apis.WithUserAgent)
	default:
		secs, ok := v.(float64)
		if !ok {
			return nil, invalidArgError{field: key, rule: optionRule, message: "option is not a number"}
		}
		return apis.WithTimeout(seconds(secs)), nil
	}
}

// stringOpt is the string option key as an apis option built by with.
func stringOpt(key string, v any, with func(string) apis.Option) (apis.Option, error) {
	s, ok := v.(string)
	if !ok {
		return nil, invalidArgError{field: key, rule: optionRule, message: "option is not a string"}
	}
	return with(s), nil
}

// seconds is a timeout in seconds as a duration, cut to the range 0 to a year. A timeout of 0 or less is refused
// by the client.
func seconds(s float64) time.Duration {
	const year = 365 * 24 * 60 * 60
	return time.Duration(min(max(s, 0), year) * float64(time.Second))
}
