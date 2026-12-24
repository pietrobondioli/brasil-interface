// Package municipality looks up Brazilian municipalities of the IBGE table (DTB 2025) by code or by name.
package municipality

import (
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/tables/areacodes"
)

// Info is one municipality: the 7-digit IBGE code, the name as IBGE writes it, and the UF.
type Info struct {
	Code string `json:"code"`
	Name string `json:"name"`
	Uf   string `json:"uf"`
}

// dddShape is the 2-digit DDD of ListByAreaCode: trimmed, and its spaces are removed (municipality.R11, C-NORM-3).
var dddShape = &norm.Shape{Separators: " ", Alphabet: check.Decimal, Lengths: []int{2}, Rule: "municipality.R11"}

func info(r municipalitiesRow) Info {
	return Info{Code: r.code, Name: r.name, Uf: r.uf}
}

// GetByCode returns the municipality with an IBGE code, false when no row has it (municipality.R7, R8).
// The key is trimmed; any other text is simply not found, and it never raises (C-NULL-1).
func GetByCode(code string) (Info, bool) {
	want, ok := norm.Bounded(code)
	if !ok {
		return Info{}, false
	}
	want = strings.ReplaceAll(want, " ", "")
	i := slices.IndexFunc(municipalities, func(r municipalitiesRow) bool { return r.code == want })
	if i < 0 {
		return Info{}, false
	}
	return info(municipalities[i]), true
}

// GetCodeByName returns the IBGE code of the municipality with a name in a UF, or a nil pointer when no row
// has it (municipality.R3 to R6). Accents, ASCII case and spaces do not matter. A UF outside the 27 codes is
// invalid_argument (municipality.R2).
func GetCodeByName(name, uf string) (*string, error) {
	u, err := norm.UF("municipality.getCodeByName", uf)
	if err != nil {
		return nil, err
	}
	var none *string
	want, ok := norm.Bounded(name)
	if !ok {
		return none, nil
	}
	want = norm.FoldName(want)
	i := slices.IndexFunc(municipalities, func(r municipalitiesRow) bool {
		return r.uf == u && norm.FoldName(r.name) == want
	})
	if i < 0 {
		return none, nil
	}
	code := municipalities[i].code
	return &code, nil
}

// List returns every municipality, in code order (municipality.R10). It raises no error.
func List() []Info {
	out := make([]Info, 0, len(municipalities))
	for _, r := range municipalities {
		out = append(out, info(r))
	}
	return out
}

// ListByAreaCode returns the current municipalities of one DDD, in code order (municipality.R11). A value that is
// not 2 digits is invalid_input, and so is a 2-digit value that is not one of the 67 DDDs.
func ListByAreaCode(ddd string) ([]Info, error) {
	d, err := norm.Require("municipality.listByAreaCode", ddd, dddShape)
	if err != nil {
		return nil, err
	}
	codes := map[string]bool{}
	for _, r := range areacodes.AreaCodes {
		if r.Ddd == d {
			codes[r.Code] = true
		}
	}
	if len(codes) == 0 {
		return nil, norm.Fail(
			brasilinterface.KindInvalidInput, "municipality.listByAreaCode", "", "municipality.R11",
			"not one of the 67 DDDs",
		)
	}
	return rowsIn(codes), nil
}

// rowsIn is the municipalities whose code is in codes, in code order.
func rowsIn(codes map[string]bool) []Info {
	out := []Info{}
	for _, r := range municipalities {
		if codes[r.code] {
			out = append(out, info(r))
		}
	}
	return out
}
