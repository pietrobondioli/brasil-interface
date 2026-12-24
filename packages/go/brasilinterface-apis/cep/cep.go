// Package cep reads Brazilian addresses by CEP from ViaCEP or BrasilAPI, and searches ViaCEP by UF, city and street
// (cep.R9 to cep.R28). A provider is not a rule source, and its result does not prove that a CEP exists (DEC-53,
// cep.R10).
package cep

import (
	"context"
	"encoding/json"
	"net/url"
	"regexp"
	"strings"
	"unicode/utf8"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

const (
	viaCepURL    = "https://viacep.com.br"
	brasilAPIURL = "https://brasilapi.com.br"
)

// eightDigits is a CEP in its canonical form (cep.R1). \d is ASCII only in Go.
var eightDigits = regexp.MustCompile(`^\d{8}$`)

// Provider is the provider of GetAddressInfo (cep.R23). Its values are the variables below, and the zero value is the
// default, ViaCEP. The type makes any other provider impossible to write (C-NAME-4), so case cep.getAddressInfo.0006
// is n/a for Go.
type Provider struct{ name string }

// The providers of GetAddressInfo.
var (
	ProviderViaCep    = Provider{"viaCep"}
	ProviderBrasilAPI = Provider{"brasilApi"}
)

// Address is an address by CEP. Only the fields both providers give (cep.R24, DEC-159). Empty text is what the
// provider has none of.
type Address struct {
	Cep          string `json:"cep"` // eight digits, no hyphen
	Uf           string `json:"uf"`
	City         string `json:"city"`
	Neighborhood string `json:"neighborhood"`
	Street       string `json:"street"`
}

// The raw records of the replies, by the wire names of each provider. A pointer tells a missing or null key from
// an empty one.
type (
	rawViaCep struct {
		Cep        *string `json:"cep"`
		Uf         *string `json:"uf"`
		Localidade *string `json:"localidade"`
		Bairro     *string `json:"bairro"`
		Logradouro *string `json:"logradouro"`
	}
	rawBrasilAPI struct {
		Cep          *string `json:"cep"`
		State        *string `json:"state"`
		City         *string `json:"city"`
		Neighborhood *string `json:"neighborhood"`
		Street       *string `json:"street"`
	}
)

// GetAddressInfoOption is an option of GetAddressInfo: a client option (an apis.Option), or WithProvider. Only
// GetAddressInfo takes it, so WithProvider does not compile on another function (C-NET-5).
type GetAddressInfoOption interface {
	Apply(*apis.Config)
}

// providerOption is WithProvider: the provider, and no client option.
type providerOption struct{ provider Provider }

// Apply sets no client option; GetAddressInfo reads the provider.
func (providerOption) Apply(*apis.Config) {}

// WithProvider sets the provider of GetAddressInfo: ProviderViaCep (the default) or ProviderBrasilAPI (cep.R23). A
// base URL given applies to the provider chosen.
func WithProvider(p Provider) GetAddressInfoOption {
	return providerOption{provider: p}
}

// GetAddressInfo returns the address of a CEP, or a nil pointer when the provider does not have it (cep.R11, R26,
// R27). The value may have the separators . - and spaces; eight digits must remain (cep.R9). The provider is viaCep
// (the default) or brasilApi (cep.R23, DEC-158).
//
// Errors: invalid_input for a value that is not eight digits, with no request; not_found when ViaCEP answers 404; the
// kinds of C-ERR-2 otherwise.
func GetAddressInfo(ctx context.Context, value string, opts ...GetAddressInfoOption) (*Address, error) {
	const function = "cep.getAddressInfo"
	provider, clientOpts := settingsOf(opts)
	c, err := client.New(ctx, function, baseOf(provider), clientOpts)
	if err != nil {
		return nil, err
	}
	key, err := cepOf(function, value)
	if err != nil {
		return nil, err
	}
	if provider == ProviderBrasilAPI {
		return brasilAPIOne(ctx, c, "/api/cep/v2/"+key)
	}
	return viaCepOne(ctx, c, "/ws/"+key+"/json/")
}

// GetInfoByAddress searches ViaCEP for the addresses of a UF, city and street. The UF is one of the 27 codes; the
// city and the street are trimmed and need at least three characters each (cep.R13, R28). The result is in the
// order of ViaCEP, at most 50 (cep.R14). With no match it is an empty list.
//
// Errors: invalid_argument for an unknown UF; invalid_input for a city or street of fewer than three characters;
// the kinds of C-ERR-2 otherwise.
func GetInfoByAddress(ctx context.Context, uf, city, street string, opts ...apis.Option) ([]Address, error) {
	const function = "cep.getInfoByAddress"
	c, err := client.New(ctx, function, viaCepURL, opts)
	if err != nil {
		return nil, err
	}
	state, ok := client.UfOf(client.Trim(uf))
	if !ok {
		return nil, client.Refuse(function, apis.KindInvalidArgument, "uf", "C-NORM-9", "uf is not one of the 27 codes")
	}
	town, err := termOf(function, "city", city)
	if err != nil {
		return nil, err
	}
	road, err := termOf(function, "street", street)
	if err != nil {
		return nil, err
	}
	body, err := c.Body(ctx, "/ws/"+state+"/"+url.PathEscape(town)+"/"+url.PathEscape(road)+"/json/")
	if err != nil {
		return nil, err
	}
	return client.List(c, body, viaCepOf)
}

// settingsOf is the provider the options name, ViaCEP by default, and the client options. A nil option is skipped.
func settingsOf(opts []GetAddressInfoOption) (Provider, []apis.Option) {
	provider := ProviderViaCep
	var clientOpts []apis.Option
	for _, opt := range opts {
		if opt == nil {
			continue
		}
		if p, ok := opt.(providerOption); ok {
			provider = p.provider
			continue
		}
		clientOpts = append(clientOpts, func(c *apis.Config) { opt.Apply(c) })
	}
	return provider, clientOpts
}

// baseOf is the default base URL of a provider (cep.R23).
func baseOf(provider Provider) string {
	if provider == ProviderBrasilAPI {
		return brasilAPIURL
	}
	return viaCepURL
}

// Symbols and ASCII letters, which decide the rule of a CEP that is not eight digits (cep.R2, R3).
var (
	symbolRe = regexp.MustCompile(`[^A-Za-z0-9]`)
	letterRe = regexp.MustCompile(`[A-Za-z]`)
)

// cepOf is the value trimmed and without its separators, when it is eight digits. Otherwise it is invalid_input
// for the first rule the value breaks: the cap (cep.R1), a symbol (cep.R2), an ASCII letter (cep.R3), then the
// length (cep.R1).
func cepOf(function, value string) (string, error) {
	if client.OverCap(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, "cep", "cep.R1", "cep is over 256 code points")
	}
	if !utf8.ValidString(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, "cep", "C-NORM-1", "cep is not valid text")
	}
	key := client.Plain(value, ".- ")
	if !eightDigits.MatchString(key) {
		return "", client.Refuse(function, apis.KindInvalidInput, "cep", wrongCepRule(key), "cep is not 8 digits")
	}
	return key, nil
}

// wrongCepRule is the rule of a value that is not eight digits: a symbol (cep.R2), an ASCII letter (cep.R3), else
// the length (cep.R1).
func wrongCepRule(key string) string {
	switch {
	case symbolRe.MatchString(key):
		return "cep.R2"
	case letterRe.MatchString(key):
		return "cep.R3"
	default:
		return "cep.R1"
	}
}

// termOf is a city or a street, trimmed, when it is valid text with at least three characters (cep.R13, C-NORM-1).
func termOf(function, field, value string) (string, error) {
	if client.OverCap(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, field, "cep.R13", field+" is over 256 code points")
	}
	if !utf8.ValidString(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, field, "C-NORM-1", field+" is not valid text")
	}
	term := client.Trim(value)
	if utf8.RuneCountInString(term) < 3 {
		return "", client.Refuse(
			function, apis.KindInvalidInput, field, "cep.R13", field+" has fewer than 3 characters",
		)
	}
	return term, nil
}

// viaCepOne is the address of a ViaCEP reply. A reply with erro "true" (or true) is none (cep.R26). A 404 is
// not_found, from Body.
func viaCepOne(ctx context.Context, c *client.Client, path string) (*Address, error) {
	body, err := c.Body(ctx, path)
	if err != nil {
		return nil, err
	}
	if isErro(body) {
		var none *Address
		return none, nil
	}
	return client.One(c, body, viaCepOf)
}

// brasilAPIOne is the address of a BrasilAPI reply. A 404 is none for every cause, because the service does not tell
// a CEP that is missing from one whose service is down (cep.R27, DEC-160).
func brasilAPIOne(ctx context.Context, c *client.Client, path string) (*Address, error) {
	reply, err := c.Get(ctx, path)
	if err != nil {
		return nil, err
	}
	if reply.NotFound {
		var none *Address
		return none, nil
	}
	return client.One(c, reply.Body, brasilAPIOf)
}

// isErro reports whether body is an object whose erro is "true" or true: ViaCEP's answer to a CEP it does not have
// (cep.R26). Any other body is left to the reader.
func isErro(body []byte) bool {
	var b struct {
		Erro json.RawMessage `json:"erro"`
	}
	if json.Unmarshal(body, &b) != nil {
		return false
	}
	return string(b.Erro) == `"true"` || string(b.Erro) == "true"
}

// viaCepOf is an Address from a ViaCEP record. Its CEP has a hyphen to drop (cep.R25).
func viaCepOf(r rawViaCep) (Address, bool) {
	if r.Cep == nil || r.Uf == nil || r.Localidade == nil || r.Bairro == nil || r.Logradouro == nil {
		return Address{}, false
	}
	cep := strings.Replace(*r.Cep, "-", "", 1)
	if !eightDigits.MatchString(cep) {
		return Address{}, false
	}
	return Address{Cep: cep, Uf: *r.Uf, City: *r.Localidade, Neighborhood: *r.Bairro, Street: *r.Logradouro}, true
}

// brasilAPIOf is an Address from a BrasilAPI record (cep.R25).
func brasilAPIOf(r rawBrasilAPI) (Address, bool) {
	if r.Cep == nil || r.State == nil || r.City == nil || r.Neighborhood == nil || r.Street == nil {
		return Address{}, false
	}
	if !eightDigits.MatchString(*r.Cep) {
		return Address{}, false
	}
	return Address{Cep: *r.Cep, Uf: *r.State, City: *r.City, Neighborhood: *r.Neighborhood, Street: *r.Street}, true
}
