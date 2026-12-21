// Package municipality looks up Brazilian municipalities of the IBGE table (DTB 2025) by code or by name.
package municipality

import (
	"slices"
	"strings"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info is one municipality: the 7-digit IBGE code, the name as IBGE writes it, and the UF.
type Info struct {
	Code string `json:"code"`
	Name string `json:"name"`
	Uf   string `json:"uf"`
}

// GetByCode returns the municipality with an IBGE code, false when no row has it (municipality.R7, R8).
// The key is trimmed; any other text is simply not found, and it never raises (C-NULL-1).
func GetByCode(code string) (Info, bool) {
	want, ok := norm.Bounded(code)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(municipalities, func(r municipalitiesRow) bool { return r.code == want })
	if i < 0 {
		return Info{}, false
	}
	r := municipalities[i]
	return Info{Code: r.code, Name: r.name, Uf: r.uf}, true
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
	want = fold(want)
	i := slices.IndexFunc(municipalities, func(r municipalitiesRow) bool {
		return r.uf == u && fold(r.name) == want
	})
	if i < 0 {
		return none, nil
	}
	code := municipalities[i].code
	return &code, nil
}

// fold is the form two names are compared in: one space between words, no accents, ASCII lower case
// (municipality.R3, C-NORM-10).
func fold(name string) string {
	return strings.Map(func(r rune) rune {
		switch r {
		case 'á', 'à', 'â', 'ã', 'ä', 'Á', 'À', 'Â', 'Ã', 'Ä':
			return 'a'
		case 'ç', 'Ç':
			return 'c'
		case 'é', 'ê', 'É', 'Ê':
			return 'e'
		case 'í', 'Í':
			return 'i'
		case 'ó', 'ô', 'õ', 'Ó', 'Ô', 'Õ':
			return 'o'
		case 'ú', 'ü', 'Ú', 'Ü':
			return 'u'
		}
		if r >= 'A' && r <= 'Z' {
			return r + ('a' - 'A')
		}
		return r
	}, norm.Collapse(name))
}
