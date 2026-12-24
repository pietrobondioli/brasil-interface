// Package ibge reads IBGE localities and CNAE (ibge.R1 to ibge.R14).
package ibge

import (
	"context"
	"encoding/json"
	"fmt"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"unicode/utf8"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

const baseURL = "https://servicodados.ibge.gov.br"

var sevenDigits = regexp.MustCompile(`^\d{7}$`)

// codeOf is the code of a call, trimmed and of seven digits (ibge.R2). Bytes that are not UTF-8 are invalid_input
// before any request (C-NORM-1).
func codeOf(function, code string) (string, error) {
	if client.OverCap(code) {
		return "", client.Refuse(function, apis.KindInvalidArgument, "code", "ibge.R2", "code is over 256 code points")
	}
	if !utf8.ValidString(code) {
		return "", client.Refuse(function, apis.KindInvalidInput, "code", "C-NORM-1", "code is not valid text")
	}
	id := client.Trim(code)
	if !sevenDigits.MatchString(id) {
		return "", client.Refuse(function, apis.KindInvalidArgument, "code", "ibge.R2", "code is not 7 digits")
	}
	return id, nil
}

// Region is one of the five regions.
type Region struct {
	IbgeCode string `json:"ibgeCode"`
	Code     string `json:"code"`
	Name     string `json:"name"`
}

// State is a state or the Distrito Federal.
type State struct {
	IbgeCode string `json:"ibgeCode"`
	Uf       string `json:"uf"`
	Name     string `json:"name"`
	Region   Region `json:"region"`
}

// Municipality is a municipality. Its IBGE code has 7 digits.
type Municipality struct {
	IbgeCode string `json:"ibgeCode"`
	Name     string `json:"name"`
	Uf       string `json:"uf"`
}

// CnaeSubclass is a CNAE subclass. Its code has 7 digits.
type CnaeSubclass struct {
	Code         string   `json:"code"`
	Description  string   `json:"description"`
	ClassCode    string   `json:"classCode"`
	Observations []string `json:"observations"`
}

// ident is an id the API writes as a number or as text. Both read as text.
type ident string

func (i *ident) UnmarshalJSON(b []byte) error {
	var s string
	if err := json.Unmarshal(b, &s); err == nil {
		*i = ident(s)
		return nil
	}
	var n uint64
	if err := json.Unmarshal(b, &n); err != nil {
		return fmt.Errorf("id: %w", err)
	}
	*i = ident(strconv.FormatUint(n, 10))
	return nil
}

// The raw records of the replies. Pointers and the list check tell a missing or null key from an empty one.
type (
	rawRegion struct {
		ID    *ident  `json:"id"`
		Sigla *string `json:"sigla"`
		Nome  *string `json:"nome"`
	}
	rawState struct {
		ID     *ident     `json:"id"`
		Sigla  *string    `json:"sigla"`
		Nome   *string    `json:"nome"`
		Regiao *rawRegion `json:"regiao"`
	}
	rawUf struct {
		Sigla *string `json:"sigla"`
	}
	rawIntermediate struct {
		UF *rawUf `json:"UF"`
	}
	rawImmediate struct {
		Intermediate *rawIntermediate `json:"regiao-intermediaria"`
	}
	rawMunicipality struct {
		ID        *ident        `json:"id"`
		Nome      *string       `json:"nome"`
		Immediate *rawImmediate `json:"regiao-imediata"`
	}
	rawClass struct {
		ID *ident `json:"id"`
	}
	rawCnae struct {
		ID          *ident    `json:"id"`
		Descricao   *string   `json:"descricao"`
		Classe      *rawClass `json:"classe"`
		Observacoes []string  `json:"observacoes"`
	}
)

// ListStates returns the 27 states, by UF.
func ListStates(ctx context.Context, opts ...apis.Option) ([]State, error) {
	c, err := client.New(ctx, "ibge.listStates", baseURL, opts)
	if err != nil {
		return nil, err
	}
	body, err := c.Body(ctx, "/api/v1/localidades/estados")
	if err != nil {
		return nil, err
	}
	states, err := client.List(c, body, stateOf)
	if err != nil {
		return nil, err
	}
	slices.SortStableFunc(states, func(a, b State) int { return strings.Compare(a.Uf, b.Uf) })
	return states, nil
}

// ListRegions returns the five regions, by code.
func ListRegions(ctx context.Context, opts ...apis.Option) ([]Region, error) {
	c, err := client.New(ctx, "ibge.listRegions", baseURL, opts)
	if err != nil {
		return nil, err
	}
	body, err := c.Body(ctx, "/api/v1/localidades/regioes")
	if err != nil {
		return nil, err
	}
	regions, err := client.List(c, body, regionOf)
	if err != nil {
		return nil, err
	}
	slices.SortStableFunc(regions, func(a, b Region) int { return strings.Compare(a.Code, b.Code) })
	return regions, nil
}

// ListMunicipalities returns the municipalities of uf, by IBGE code. uf is one of the 27 codes, in any case
// (C-NORM-9).
//
// Errors: invalid_argument for an unknown uf; the kinds of C-ERR-2 otherwise.
func ListMunicipalities(ctx context.Context, uf string, opts ...apis.Option) ([]Municipality, error) {
	const function = "ibge.listMunicipalities"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	code, ok := client.UfOf(client.Trim(uf))
	if !ok {
		return nil, client.Refuse(function, apis.KindInvalidArgument, "uf", "C-NORM-9", "uf is not one of the 27 codes")
	}
	body, err := c.Body(ctx, "/api/v1/localidades/estados/"+code+"/municipios")
	if err != nil {
		return nil, err
	}
	municipalities, err := client.List(c, body, municipalityOf)
	if err != nil {
		return nil, err
	}
	slices.SortStableFunc(municipalities, func(a, b Municipality) int {
		return strings.Compare(a.IbgeCode, b.IbgeCode)
	})
	return municipalities, nil
}

// codeOf is the code of seven digits, after the cap of C-NORM-8 and the spaces of C-NORM-3 (ibge.R2).
func codeOf(function, code string) (string, error) {
	if client.OverCap(code) {
		return "", client.Refuse(function, apis.KindInvalidArgument, "code", "ibge.R2", "code is over 256 code points")
	}
	id := strings.ReplaceAll(client.Trim(code), " ", "")
	if !sevenDigits.MatchString(id) {
		return "", client.Refuse(function, apis.KindInvalidArgument, "code", "ibge.R2", "code is not 7 digits")
	}
	return id, nil
}

// GetMunicipality returns the municipality with a 7-digit IBGE code, or a nil pointer when IBGE has none.
//
// Errors: invalid_argument for a code that is not 7 digits; the kinds of C-ERR-2 otherwise.
func GetMunicipality(ctx context.Context, code string, opts ...apis.Option) (*Municipality, error) {
	const function = "ibge.getMunicipality"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	id, err := codeOf(function, code)
	if err != nil {
		return nil, err
	}
	body, err := c.Body(ctx, "/api/v1/localidades/municipios/"+id)
	if err != nil {
		return nil, err
	}
	if client.Trim(string(body)) == "[]" {
		var none *Municipality
		return none, nil
	}
	return client.One(c, body, municipalityOf)
}

// GetCnae returns the CNAE subclass with a 7-digit code, or a nil pointer when IBGE has none.
//
// Errors: invalid_argument for a code that is not 7 digits; the kinds of C-ERR-2 otherwise.
func GetCnae(ctx context.Context, code string, opts ...apis.Option) (*CnaeSubclass, error) {
	const function = "ibge.getCnae"
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	id, err := codeOf(function, code)
	if err != nil {
		return nil, err
	}
	body, err := c.Body(ctx, "/api/v2/cnae/subclasses/"+id)
	if err != nil {
		return nil, err
	}
	if client.Trim(string(body)) == "[]" {
		var none *CnaeSubclass
		return none, nil
	}
	return client.One(c, body, cnaeOf)
}

func regionOf(r rawRegion) (Region, bool) {
	if r.ID == nil || r.Sigla == nil || r.Nome == nil {
		return Region{}, false
	}
	return Region{IbgeCode: string(*r.ID), Code: *r.Sigla, Name: *r.Nome}, true
}

func stateOf(r rawState) (State, bool) {
	if r.ID == nil || r.Sigla == nil || r.Nome == nil || r.Regiao == nil {
		return State{}, false
	}
	region, ok := regionOf(*r.Regiao)
	if !ok {
		return State{}, false
	}
	return State{IbgeCode: string(*r.ID), Uf: *r.Sigla, Name: *r.Nome, Region: region}, true
}

// municipalityOf reads the UF under regiao-imediata, because microrregiao is null for some municipalities (ibge.R8).
func municipalityOf(r rawMunicipality) (Municipality, bool) {
	if r.ID == nil || r.Nome == nil || r.Immediate == nil || r.Immediate.Intermediate == nil ||
		r.Immediate.Intermediate.UF == nil || r.Immediate.Intermediate.UF.Sigla == nil {
		return Municipality{}, false
	}
	return Municipality{IbgeCode: string(*r.ID), Name: *r.Nome, Uf: *r.Immediate.Intermediate.UF.Sigla}, true
}

func cnaeOf(r rawCnae) (CnaeSubclass, bool) {
	if r.ID == nil || r.Descricao == nil || r.Classe == nil || r.Classe.ID == nil || r.Observacoes == nil {
		return CnaeSubclass{}, false
	}
	return CnaeSubclass{
		Code:         string(*r.ID),
		Description:  *r.Descricao,
		ClassCode:    string(*r.Classe.ID),
		Observations: r.Observacoes,
	}, true
}
