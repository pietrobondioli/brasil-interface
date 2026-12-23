// Package brasilapi reads BrasilAPI, a community service that puts Brazilian public data behind one API
// (brasilApi.R1 to brasilApi.R20). Each function makes one GET and reads one record or one list. No key.
package brasilapi

import (
	"cmp"
	"context"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"unicode/utf8"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

const baseURL = "https://brasilapi.com.br"

// maxSafeInteger is 2^53 - 1, the largest whole number a JSON reader keeps exactly (brasilApi.R19).
const maxSafeInteger = 1<<53 - 1

// The forms of the keys, after the separators are removed (C-NORM-3, C-NORM-4). \d is ASCII only in Go.
var (
	cnpjForm   = regexp.MustCompile(`^\d{14}$`)
	dddForm    = regexp.MustCompile(`^\d{2}$`)
	isbnForm   = regexp.MustCompile(`^(?i:\d{9}[0-9X]|\d{13})$`)
	ncmForm    = regexp.MustCompile(`^\d{8}$`)
	domainForm = regexp.MustCompile(`^(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+br$`)
)

// Cnpj returns the company with a CNPJ. The dots, slashes, hyphens and spaces are dropped; 14 digits must remain
// (brasilApi.R3). The CNPJ check digit is not checked here (C-SIG-2).
//
// Errors: invalid_argument for a value that is not 14 digits once the separators are dropped, including one with
// letters; invalid_input when the service refuses the number; not_found when it has no record; the kinds of C-ERR-2
// otherwise.
func Cnpj(ctx context.Context, value string, opts ...apis.Option) (CnpjInfo, error) {
	const function = "brasilApi.cnpj"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return CnpjInfo{}, err
	}
	key, err := keyOf(function, "cnpj", "brasilApi.R3", value, "./ -", cnpjForm)
	if err != nil {
		return CnpjInfo{}, err
	}
	return record(ctx, c.Refusing("cnpj", "brasilApi.R3"), "/api/cnpj/v1/"+key, cnpjOf)
}

// Banks returns the banks and payment institutions, by ISPB (brasilApi.R5).
//
// Errors: the kinds of C-ERR-2.
func Banks(ctx context.Context, opts ...apis.Option) ([]Bank, error) {
	return list(ctx, "brasilApi.banks", "/api/banks/v1", opts, bankOf,
		func(a, b Bank) int { return strings.Compare(a.Ispb, b.Ispb) })
}

// Ddd returns the UF and the cities of an area code, or a nil pointer when the code does not exist (brasilApi.R6,
// R7). The code is two digits.
//
// Errors: invalid_argument for a value that is not two digits; invalid_input when the service refuses the code
// (00); the kinds of C-ERR-2 otherwise.
func Ddd(ctx context.Context, value string, opts ...apis.Option) (*DddInfo, error) {
	const function = "brasilApi.ddd"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	key, err := keyOf(function, "ddd", "brasilApi.R6", value, "", dddForm)
	if err != nil {
		return nil, err
	}
	return lookup(ctx, c.Refusing("ddd", "brasilApi.R6"), "/api/ddd/v1/"+key, dddOf)
}

// Holidays returns the national holidays of a year, by date and then by name (brasilApi.R8, R9). The year is 1900
// to 2199.
//
// Errors: invalid_argument for a year outside 1900 to 2199; the kinds of C-ERR-2 otherwise.
func Holidays(ctx context.Context, year int64, opts ...apis.Option) ([]Holiday, error) {
	const function = "brasilApi.holidays"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	if year < 1900 || year > 2199 {
		return nil, client.Refuse(
			function, apis.KindInvalidArgument, "year", "brasilApi.R8", "year is outside 1900 to 2199",
		)
	}
	holidays, err := records(ctx, c, "/api/feriados/v1/"+strconv.FormatInt(year, 10), holidayOf)
	if err != nil {
		return nil, err
	}
	slices.SortStableFunc(holidays, func(a, b Holiday) int {
		return cmp.Or(strings.Compare(a.Date, b.Date), strings.Compare(a.Name, b.Name))
	})
	return holidays, nil
}

// Fipe returns the car brands of the FIPE table, by code (brasilApi.R10). The price lookup is not specified
// (DEC-161).
//
// Errors: the kinds of C-ERR-2.
func Fipe(ctx context.Context, opts ...apis.Option) ([]FipeBrand, error) {
	return list(ctx, "brasilApi.fipe", "/api/fipe/marcas/v1", opts, brandOf,
		func(a, b FipeBrand) int { return strings.Compare(a.Code, b.Code) })
}

// Isbn returns the book with an ISBN-10 or ISBN-13. Spaces and hyphens are dropped; an ISBN-10 is converted to its
// ISBN-13 by the service (brasilApi.R11, R12).
//
// Errors: invalid_argument for a value that is neither form; invalid_input when the service refuses the check digit;
// not_found when it has no record; the kinds of C-ERR-2 otherwise.
func Isbn(ctx context.Context, value string, opts ...apis.Option) (IsbnBook, error) {
	const function = "brasilApi.isbn"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return IsbnBook{}, err
	}
	key, err := keyOf(function, "isbn", "brasilApi.R11", value, " -", isbnForm)
	if err != nil {
		return IsbnBook{}, err
	}
	return record(ctx, c.Refusing("isbn", "brasilApi.R11"), "/api/isbn/v1/"+strings.ToUpper(key), isbnOf)
}

// Ncm returns the NCM code, or a nil pointer when the nomenclature does not have it. The dots are dropped; eight
// digits must remain (brasilApi.R13, R14).
//
// Errors: invalid_argument for a code that is not eight digits once the dots are dropped; the kinds of C-ERR-2
// otherwise.
func Ncm(ctx context.Context, value string, opts ...apis.Option) (*NcmCode, error) {
	const function = "brasilApi.ncm"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	key, err := keyOf(function, "code", "brasilApi.R13", value, ".", ncmForm)
	if err != nil {
		return nil, err
	}
	return lookup(ctx, c, "/api/ncm/v1/"+key, ncmOf)
}

// PixParticipants returns the institutions that take part in Pix, by ISPB (brasilApi.R15).
//
// Errors: the kinds of C-ERR-2.
func PixParticipants(ctx context.Context, opts ...apis.Option) ([]PixParticipant, error) {
	return list(ctx, "brasilApi.pixParticipants", "/api/pix/v1/participants", opts, participantOf,
		func(a, b PixParticipant) int { return strings.Compare(a.Ispb, b.Ispb) })
}

// RegistroBrAvailability says whether a .br domain is free to register. The domain is trimmed and lower-cased in
// ASCII first. This is an availability lookup, not RDAP (brasilApi.R16, R17, DEC-66).
//
// Errors: invalid_argument for a value that is not a .br name of at most 253 characters; the kinds of C-ERR-2
// otherwise.
func RegistroBrAvailability(ctx context.Context, domain string, opts ...apis.Option) (DomainAvailability, error) {
	const function = "brasilApi.registroBrAvailability"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return DomainAvailability{}, err
	}
	key, err := domainOf(function, domain)
	if err != nil {
		return DomainAvailability{}, err
	}
	return record(ctx, c, "/api/registrobr/v1/"+key, availabilityOf)
}

// Rates returns the reference rates and indexes, by name (brasilApi.R18). Each value is a decimal string.
//
// Errors: the kinds of C-ERR-2.
func Rates(ctx context.Context, opts ...apis.Option) ([]Rate, error) {
	return list(ctx, "brasilApi.rates", "/api/taxas/v1", opts, rateOf,
		func(a, b Rate) int { return strings.Compare(a.Name, b.Name) })
}

// Cptec returns the forecast of a CPTEC city by its code, or a nil pointer when the city does not exist. It does
// not search cities by name (brasilApi.R19, R20, DEC-164).
//
// Errors: invalid_argument for a code that is not from 1 to 2^53 - 1; the kinds of C-ERR-2 otherwise.
func Cptec(ctx context.Context, cityID int64, opts ...apis.Option) (*CptecForecast, error) {
	const function = "brasilApi.cptec"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	if cityID < 1 || cityID > maxSafeInteger {
		return nil, client.Refuse(
			function, apis.KindInvalidArgument, "cityId", "brasilApi.R19", "cityId is not from 1 to 2^53 - 1",
		)
	}
	return lookup(ctx, c, "/api/cptec/v1/clima/previsao/"+strconv.FormatInt(cityID, 10), forecastOf)
}

// keyOf is value with the separators removed, when the rest has the form the rule gives. Otherwise it is
// invalid_argument for field and rule (C-NORM-3, C-NORM-4).
func keyOf(function, field, rule, value, seps string, form *regexp.Regexp) (string, error) {
	if client.OverCap(value) {
		return "", client.Refuse(
			function, apis.KindInvalidArgument, field, "C-NORM-8", field+" is over 256 code points",
		)
	}
	if !utf8.ValidString(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, field, "C-NORM-1", field+" is not valid text")
	}
	key := client.Plain(value, seps)
	if !form.MatchString(key) {
		return "", client.Refuse(function, apis.KindInvalidArgument, field, rule, field+" has the wrong form")
	}
	return key, nil
}

// domainOf is value trimmed and lower-cased in ASCII, when it is a .br name of at most 253 characters (brasilApi.R16).
// Only ASCII letters are folded, so a character such as the Kelvin sign does not become k.
func domainOf(function, value string) (string, error) {
	if client.OverCap(value) {
		return "", client.Refuse(
			function, apis.KindInvalidArgument, "domain", "C-NORM-8", "domain is over 256 code points",
		)
	}
	if !utf8.ValidString(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, "domain", "C-NORM-1", "domain is not valid text")
	}
	key := strings.Map(func(r rune) rune {
		if r >= 'A' && r <= 'Z' {
			return r + 'a' - 'A'
		}
		return r
	}, client.Trim(value))
	if len(key) > 253 || !domainForm.MatchString(key) {
		return "", client.Refuse(
			function, apis.KindInvalidArgument, "domain", "brasilApi.R16", "domain is not a .br name",
		)
	}
	return key, nil
}

// list is the list of a call that takes no argument but its options, sorted by less (C-NULL-2).
func list[R, T any](ctx context.Context, function, path string, opts []apis.Option, conv func(R) (T, bool),
	less func(a, b T) int,
) ([]T, error) {
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	items, err := records(ctx, c, path, conv)
	if err != nil {
		return nil, err
	}
	slices.SortStableFunc(items, less)
	return items, nil
}

// records is the list of a 2xx reply. A 404 is not_found (C-ERR-2).
func records[R, T any](ctx context.Context, c *client.Client, path string, conv func(R) (T, bool)) ([]T, error) {
	body, err := c.Body(ctx, path)
	if err != nil {
		return nil, err
	}
	return client.List(c, body, conv)
}

// record is the one record of a 2xx reply. A 404 is not_found (C-ERR-2).
func record[R, T any](ctx context.Context, c *client.Client, path string, conv func(R) (T, bool)) (T, error) {
	var zero T
	body, err := c.Body(ctx, path)
	if err != nil {
		return zero, err
	}
	one, err := client.One(c, body, conv)
	if err != nil {
		return zero, err
	}
	return *one, nil
}

// lookup is the one record of a reply in which a 404 means none (C-NULL-1): the nil pointer.
func lookup[R, T any](ctx context.Context, c *client.Client, path string, conv func(R) (T, bool)) (*T, error) {
	reply, err := c.Get(ctx, path)
	if err != nil {
		return nil, err
	}
	if reply.NotFound {
		var none *T
		return none, nil
	}
	return client.One(c, reply.Body, conv)
}
