package ie_test

import (
	"bytes"
	"errors"
	"regexp"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/ie"
)

var (
	commercial = regexp.MustCompile(`^\d{12}$`)
	masked     = regexp.MustCompile(`^\d{3}\.\d{3}\.\d{3}\.\d{3}$`)
)

// ufsOnHold are the 26 UFs other than SP: each is unsupported for now (ie.R1).
var ufsOnHold = []string{
	"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG",
	"PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SE", "TO",
}

func TestGenerateSPIsValidForManyDraws(t *testing.T) {
	t.Parallel()
	for range 2000 {
		v, err := ie.Generate("SP")
		if err != nil || !commercial.MatchString(v) {
			t.Fatalf("Generate(SP) = %q, %v; want 12 digits", v, err)
		}
		if ok, err := ie.IsValid(v, "SP"); !ok || err != nil {
			t.Fatalf("IsValid(%q, SP) = %v, %v; want true", v, ok, err)
		}
	}
}

func TestGenerateFormattedTakesTheMask(t *testing.T) {
	t.Parallel()
	for range 100 {
		v, err := ie.Generate("SP", ie.WithFormatted(true))
		if err != nil || !masked.MatchString(v) {
			t.Fatalf("Generate(WithFormatted) = %q, %v; want ddd.ddd.ddd.ddd", v, err)
		}
		if ok, _ := ie.IsValid(v, "SP"); !ok {
			t.Fatalf("IsValid(%q, SP) = false", v)
		}
	}
}

// TestGenerateSetsDV1AndDV2 scripts the draws: 11004249 then 11 are the random positions, so DV1 at position 9
// is 0 and DV2 at position 12 is 4 (ie.R3, R4). The UF is trimmed and case-folded (ie.R1).
func TestGenerateSetsDV1AndDV2(t *testing.T) {
	t.Parallel()
	script := []byte{1, 1, 0, 0, 4, 2, 4, 9, 1, 1}
	got, err := ie.GenerateFrom(bytes.NewReader(script), " sp ")
	if err != nil || got != "110042490114" {
		t.Fatalf("GenerateFrom = %q, %v; want 110042490114", got, err)
	}
	got, err = ie.GenerateFrom(bytes.NewReader(script), "SP", ie.WithFormatted(true))
	if err != nil || got != "110.042.490.114" {
		t.Fatalf("GenerateFrom(WithFormatted) = %q, %v; want 110.042.490.114", got, err)
	}
}

func TestGenerateIsUnsupportedForEachUFOnHold(t *testing.T) {
	t.Parallel()
	for _, uf := range ufsOnHold {
		_, err := ie.Generate(uf)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindUnsupported || lib.Rule != "ie.R1" {
			t.Errorf("Generate(%q) error = %v, want unsupported ie.R1", uf, err)
		}
	}
}

func TestGenerateRejectsACodeOutsideThe27(t *testing.T) {
	t.Parallel()
	for _, uf := range []string{"XX", "SPX", "", "S P"} {
		_, err := ie.Generate(uf)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidArgument || lib.Field != "uf" {
			t.Errorf("Generate(%q) error = %v, want invalid_argument on uf", uf, err)
		}
	}
}
