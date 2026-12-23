package state_test

import (
	"errors"
	"slices"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/state"
)

const saoPaulo = "São Paulo"

func TestGetByIbgeCodeFindsTheUFAndTrimsTheKey(t *testing.T) {
	t.Parallel()
	got, ok := state.GetByIbgeCode(" 35 ")
	want := state.Info{IbgeCode: "35", Uf: "SP", Name: saoPaulo, Region: "SE"}
	if !ok || got != want {
		t.Errorf("GetByIbgeCode = %+v, %v; want %+v", got, ok, want)
	}
}

func TestGetByIbgeCodeIsNoneForAnyOtherKey(t *testing.T) {
	t.Parallel()
	for _, code := range []string{"", "3", "003", "SP", "99", "35x", "35" + strings.Repeat(" ", 300)} {
		if _, ok := state.GetByIbgeCode(code); ok {
			t.Errorf("GetByIbgeCode(%q) found a UF", code)
		}
	}
}

func TestGetNameByCodeAndGetCodeByName(t *testing.T) {
	t.Parallel()
	if name, ok := state.GetNameByCode("35"); !ok || name != saoPaulo {
		t.Errorf("GetNameByCode(35) = %q, %v", name, ok)
	}
	if _, ok := state.GetNameByCode("99"); ok {
		t.Error("GetNameByCode(99) found a UF")
	}
	if code, ok := state.GetCodeByName("Pará"); !ok || code != "15" {
		t.Errorf("GetCodeByName(Pará) = %q, %v", code, ok)
	}
}

func TestGetCodeByNameFoldsAccentsCaseAndSpaces(t *testing.T) {
	t.Parallel()
	for name, want := range map[string]string{"sao  paulo": "35", "  São   Paulo ": "35", "PARÁ": "15"} {
		if got, ok := state.GetCodeByName(name); !ok || got != want {
			t.Errorf("GetCodeByName(%q) = %q, %v; want %q", name, got, ok, want)
		}
	}
	for _, name := range []string{"", "Par", "Fernando de Noronha"} {
		if _, ok := state.GetCodeByName(name); ok {
			t.Errorf("GetCodeByName(%q) found a UF; a partial name is no match", name)
		}
	}
}

func TestGetTimezoneGivesTheOffsetOfEachUF(t *testing.T) {
	t.Parallel()
	const brasilia = "-03:00"
	cases := []struct{ uf, want string }{
		{"AC", "-05:00"},
		{"DF", brasilia},
		{" ms ", "-04:00"},
		{"sp", brasilia},
		{"RR", "-04:00"},
		{"SP" + strings.Repeat(" ", 300), brasilia},
	}
	for _, c := range cases {
		if got, err := state.GetTimezone(c.uf); err != nil || got != c.want {
			t.Errorf("GetTimezone(%q) = %q, %v; want %q", c.uf, got, err, c.want)
		}
	}
}

func TestGetTimezoneRefusesAMAndUnknownUFs(t *testing.T) {
	t.Parallel()
	for uf, kind := range map[string]brasilinterface.Kind{
		"AM": brasilinterface.KindUnsupported,
		"XX": brasilinterface.KindInvalidArgument,
	} {
		_, err := state.GetTimezone(uf)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != kind {
			t.Errorf("GetTimezone(%q) = %v, want kind %s", uf, err, kind)
		}
	}
}

func TestGetTimezoneNamesTheUFFieldOnInvalidArgument(t *testing.T) {
	t.Parallel()
	_, err := state.GetTimezone("XX")
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Field != "uf" {
		t.Errorf("GetTimezone(XX) = %v, want field uf", err)
	}
}

func TestEveryRowHasAnOffsetExceptAM(t *testing.T) {
	t.Parallel()
	for _, s := range state.List() {
		_, err := state.GetTimezone(s.Uf)
		if s.Uf == "AM" {
			continue
		}
		if err != nil {
			t.Errorf("GetTimezone(%s) = %v", s.Uf, err)
		}
	}
}

func TestGetCapitalGivesTheCapitalOfEachUF(t *testing.T) {
	t.Parallel()
	cases := []struct{ uf, want string }{
		{"SP", saoPaulo}, {"DF", "Brasília"}, {"AC", "Rio Branco"}, {"AM", "Manaus"},
	}
	for _, c := range cases {
		if got, err := state.GetCapital(c.uf); err != nil || got != c.want {
			t.Errorf("GetCapital(%q) = %q, %v; want %q", c.uf, got, err, c.want)
		}
	}
}

func TestGetCapitalRefusesAnUnknownUF(t *testing.T) {
	t.Parallel()
	_, err := state.GetCapital("XX")
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidArgument || lib.Field != "uf" {
		t.Errorf("GetCapital(XX) = %v, want invalid_argument on uf", err)
	}
}

func TestListIsTheTwentySevenUFsInCodeOrder(t *testing.T) {
	t.Parallel()
	list := state.List()
	if len(list) != 27 {
		t.Fatalf("List has %d UFs, want 27", len(list))
	}
	for i := 1; i < len(list); i++ {
		if list[i-1].IbgeCode >= list[i].IbgeCode {
			t.Errorf("List is not in code order at %s", list[i].IbgeCode)
		}
	}
	if list[0].Uf != "RO" || list[26].Uf != "DF" {
		t.Errorf("List ends at %s and %s, want RO and DF", list[0].Uf, list[26].Uf)
	}
}

func TestListByRegionFoldsTheRegion(t *testing.T) {
	t.Parallel()
	cases := []struct {
		region string
		want   int
	}{{"SE", 4}, {" n ", 7}, {"CO", 4}, {"NE", 9}, {"S", 3}, {"N" + strings.Repeat(" ", 300), 7}}
	for _, c := range cases {
		got, err := state.ListByRegion(c.region)
		if err != nil || len(got) != c.want {
			t.Errorf("ListByRegion(%q) has %d UFs, %v; want %d", c.region, len(got), err, c.want)
		}
	}
}

func TestListByRegionRefusesAnyOtherRegion(t *testing.T) {
	t.Parallel()
	for _, region := range []string{"", "XX", "S1", "CENTRO"} {
		_, err := state.ListByRegion(region)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidArgument || lib.Field != "region" {
			t.Errorf("ListByRegion(%q) = %v, want invalid_argument on region", region, err)
		}
	}
}

func TestGetRegionsInCodeOrder(t *testing.T) {
	t.Parallel()
	want := []state.RegionInfo{
		{Code: "CO", Name: "Centro-Oeste"},
		{Code: "N", Name: "Norte"},
		{Code: "NE", Name: "Nordeste"},
		{Code: "S", Name: "Sul"},
		{Code: "SE", Name: "Sudeste"},
	}
	if got := state.GetRegions(); !slices.Equal(got, want) {
		t.Errorf("GetRegions = %+v, want %+v", got, want)
	}
}
