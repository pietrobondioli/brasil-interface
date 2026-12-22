// Package state looks up the 27 Brazilian federative units (UFs): the 2-digit IBGE code, the abbreviation, the name,
// the region, the UTC offset and the capital (state.R1 to R13). The table is fixed and nothing is fetched.
package state

import (
	"maps"
	"slices"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info is one UF: its 2-digit IBGE code, its abbreviation, its name as IBGE writes it, and its region code.
type Info struct {
	IbgeCode string `json:"ibgeCode"`
	Uf       string `json:"uf"`
	Name     string `json:"name"`
	Region   string `json:"region"`
}

// RegionInfo is one region: its code (N, NE, SE, S or CO) and its name.
type RegionInfo struct {
	Code string `json:"code"`
	Name string `json:"name"`
}

// regionShape reads a region code: trimmed, ASCII letters upper-cased, any length (state.R6). Text that is not
// letters comes back as "", which is no region.
var regionShape = &norm.Shape{Upper: true, Alphabet: check.Upper, AnyLength: true}

func info(r *statesRow) Info {
	return Info{IbgeCode: r.ibgeCode, Uf: r.uf, Name: r.name, Region: r.region}
}

// GetByIbgeCode returns the UF with this 2-digit IBGE code, false when no row has it (state.R4). The key is trimmed.
// Any other text is not found, and it never raises (C-NULL-1).
func GetByIbgeCode(code string) (Info, bool) {
	key := norm.Trim(code)
	i := slices.IndexFunc(states, func(r statesRow) bool { return r.ibgeCode == key })
	if i < 0 {
		return Info{}, false
	}
	return info(&states[i]), true
}

// GetNameByCode returns the name of the UF with this IBGE code, false when there is none (state.R2, R4).
func GetNameByCode(code string) (string, bool) {
	r, ok := GetByIbgeCode(code)
	return r.Name, ok
}

// GetCodeByName returns the IBGE code of the UF with this name, false when there is none (state.R7). The name is
// compared after trim, accent and case folding, and repeated spaces read as one. A partial name is not a match.
func GetCodeByName(name string) (string, bool) {
	raw, ok := norm.Bounded(name)
	if !ok {
		return "", false
	}
	want := norm.FoldName(raw)
	i := slices.IndexFunc(states, func(r statesRow) bool { return norm.FoldName(r.name) == want })
	if i < 0 {
		return "", false
	}
	return states[i].ibgeCode, true
}

// findUF returns the row of the UF. An abbreviation outside the 27 is invalid_argument with field uf (state.R5).
func findUF(fn, uf string) (*statesRow, error) {
	code, err := norm.UF(fn, uf)
	if err != nil {
		return nil, norm.Fail(brasilinterface.KindInvalidArgument, fn, "uf", "state.R5", "uf is not one of the 27 codes")
	}
	return &states[slices.IndexFunc(states, func(r statesRow) bool { return r.uf == code })], nil
}

// GetTimezone returns the UTC offset of the UF as -HH:MM (state.R12). An abbreviation outside the 27 is
// invalid_argument with field uf (state.R5). AM has two offsets and no table tells them apart, so it is unsupported
// (state.R11, DEC-118).
func GetTimezone(uf string) (string, error) {
	const fn = "state.getTimezone"
	r, err := findUF(fn, uf)
	if err != nil {
		return "", err
	}
	if r.timezone == "" {
		return "", norm.Fail(
			brasilinterface.KindUnsupported, fn, "", "state.R11", "the offset of AM needs a municipality table",
		)
	}
	return r.timezone, nil
}

// GetCapital returns the capital of the UF as a municipality name (state.R13). An abbreviation outside the 27 is
// invalid_argument with field uf (state.R5). AM has a capital, so it is never unsupported.
func GetCapital(uf string) (string, error) {
	r, err := findUF("state.getCapital", uf)
	if err != nil {
		return "", err
	}
	return r.capital, nil
}

// List returns the 27 UFs in IBGE code order (state.R1, R3).
func List() []Info {
	out := make([]Info, 0, len(states))
	for i := range states {
		out = append(out, info(&states[i]))
	}
	return out
}

// ListByRegion returns the UFs of one region in IBGE code order. The region is trimmed and its letters are
// upper-cased. Any other value is invalid_argument with field region (state.R6).
func ListByRegion(region string) ([]Info, error) {
	// A value that is not letters gives "", which no region has, so the error below covers it.
	code, _ := norm.Canonical(region, regionShape)
	if _, ok := regions[code]; !ok {
		return nil, norm.Fail(
			brasilinterface.KindInvalidArgument, "state.listByRegion", "region", "state.R6",
			"region is not one of N, NE, SE, S or CO",
		)
	}
	out := make([]Info, 0, len(states))
	for i := range states {
		if states[i].region == code {
			out = append(out, info(&states[i]))
		}
	}
	return out, nil
}

// GetRegions returns the five regions in code order (state.R3).
func GetRegions() []RegionInfo {
	codes := slices.Sorted(maps.Keys(regions))
	out := make([]RegionInfo, 0, len(codes))
	for _, c := range codes {
		out = append(out, RegionInfo{Code: c, Name: regions[c]})
	}
	return out
}
