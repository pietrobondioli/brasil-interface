// Package areacode maps the Brazilian DDD codes (area codes) to municipalities and UFs, from the Anatel table: 67
// DDDs and 5,571 current municipalities. Lookups never raise for an unknown municipality code.
package areacode

import (
	"maps"
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/tables/areacodes"
)

// Info is a DDD and the UFs it covers: one UF, or two for DDDs 42, 47, 49 (PR and SC) and 61 (DF and GO).
type Info struct {
	Ddd    string   `json:"ddd"`
	States []string `json:"states"`
}

// The keys: the 7-digit IBGE code (areaCode.R3) and the 2-digit DDD (areaCode.R4). Spaces are removed (C-NORM-3).
var (
	codeShape = &norm.Shape{Separators: " ", Alphabet: check.Decimal, Lengths: []int{7}, Rule: "areaCode.R3"}
	dddShape  = &norm.Shape{Separators: " ", Alphabet: check.Decimal, Lengths: []int{2}, Rule: "areaCode.R4"}
)

// GetByMunicipalityCode returns the DDD of the current municipality with this IBGE code, false when the code is
// malformed, absent or not a current municipality. It never raises an error (C-NULL-1).
func GetByMunicipalityCode(code string) (string, bool) {
	c, ok := norm.Canonical(code, codeShape)
	if !ok {
		return "", false
	}
	i := slices.IndexFunc(areacodes.AreaCodes, func(r areacodes.AreaCodesRow) bool { return r.Code == c })
	if i < 0 {
		return "", false
	}
	return areacodes.AreaCodes[i].Ddd, true
}

// GetInfo returns a DDD and its UFs. A value that is not 2 digits is invalid_input (areaCode.R4); a 2-digit value
// that is not one of the 67 DDDs is invalid_input (areaCode.R1).
func GetInfo(ddd string) (Info, error) {
	d, err := norm.Require("areaCode.getInfo", ddd, dddShape)
	if err != nil {
		return Info{}, err
	}
	states := distinctSorted(
		func(r areacodes.AreaCodesRow) bool { return r.Ddd == d },
		func(r areacodes.AreaCodesRow) string { return r.Uf },
	)
	if len(states) == 0 {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidInput, "areaCode.getInfo", "", "areaCode.R1", "not one of the 67 DDDs",
		)
	}
	return Info{Ddd: d, States: states}, nil
}

// ListByState returns the DDDs with a current municipality in the UF, sorted. An unknown UF is invalid_argument
// (C-NORM-9).
func ListByState(uf string) ([]string, error) {
	u, err := norm.UF("areaCode.listByState", uf)
	if err != nil {
		return nil, err
	}
	return distinctSorted(
		func(r areacodes.AreaCodesRow) bool { return r.Uf == u },
		func(r areacodes.AreaCodesRow) string { return r.Ddd },
	), nil
}

// distinctSorted is pick of every row that match accepts, with no repeats, sorted.
func distinctSorted(match func(areacodes.AreaCodesRow) bool, pick func(areacodes.AreaCodesRow) string) []string {
	set := map[string]bool{}
	for _, r := range areacodes.AreaCodes {
		if match(r) {
			set[pick(r)] = true
		}
	}
	return slices.Sorted(maps.Keys(set))
}
