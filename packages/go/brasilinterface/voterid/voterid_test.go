package voterid_test

import (
	"bytes"
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/voterid"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	if !voterid.IsValid("102345670388") {
		t.Fatal("IsValid(102345670388) = false, want true")
	}
	if !voterid.IsValid("102345670388", voterid.WithMode(voterid.ModeStrict)) {
		t.Fatal("IsValid strict = false, want true")
	}
	if voterid.IsValid("102345672984") {
		t.Fatal("IsValid with UF 29 = true, want false")
	}
}

func TestGetInfo(t *testing.T) {
	t.Parallel()
	info, err := voterid.GetInfo("102345670388")
	if err != nil || info.Uf != "RJ" {
		t.Fatalf("GetInfo = %+v, %v; want UF RJ", info, err)
	}
	if _, err := voterid.GetInfo("102345670389"); !errors.Is(err, brasilinterface.ErrInvalidCheckDigit) {
		t.Fatalf("GetInfo(bad check digit) error = %v, want invalid_check_digit", err)
	}
}

func TestGenerateIsValidInEveryMode(t *testing.T) {
	t.Parallel()
	for range 200 {
		v := voterid.Generate()
		for _, m := range []voterid.Mode{voterid.ModePermissive, voterid.ModeStrict} {
			if !voterid.IsValid(v, voterid.WithMode(m)) {
				t.Fatalf("Generate() = %q is not valid in mode %v", v, m)
			}
		}
	}
}

// TestGenerateRedrawsAnOutOfRangeUF scripts the draws: UF code 00 is outside 01-28 and is redrawn as 01.
func TestGenerateRedrawsAnOutOfRangeUF(t *testing.T) {
	t.Parallel()
	script := []byte{1, 0, 2, 3, 4, 5, 6, 7, 0, 0, 0, 1}
	got := voterid.GenerateFrom(bytes.NewReader(script))
	if len(got) != 12 || got[8:10] != "01" || !voterid.IsValid(got, voterid.WithMode(voterid.ModeStrict)) {
		t.Fatalf("GenerateFrom = %q, want a strict-valid number with UF 01", got)
	}
}

// TestAssignedValueChangesNothing assigns to voterid.ModeStrict, as any program can. The library reads
// the name the value was built with, so both values keep their meaning.
func TestAssignedValueChangesNothing(t *testing.T) {
	t.Setenv("BRASIL_INTERFACE_SERIAL", "1") // the package variable is shared, so this test is not parallel
	strict := voterid.ModeStrict
	t.Cleanup(func() { voterid.ModeStrict = strict })
	voterid.ModeStrict = voterid.ModePermissive
	if voterid.IsValid("100000010108", voterid.WithMode(strict)) {
		t.Error("strict accepts check digit 0 for SP")
	}
	if !voterid.IsValid("100000010108") {
		t.Error("the default refuses check digit 0 for SP")
	}
}
