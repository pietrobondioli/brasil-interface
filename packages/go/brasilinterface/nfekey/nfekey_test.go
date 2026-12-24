package nfekey_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/nfekey"
)

const (
	valid       = "35260747300005000101550010000000011000000013"
	validSpaced = "3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013"
	validAlnum  = "35260712ABC34501DE35550010000000011100000008"
	validCPF    = "35260700060000000060550010000000011100000309"
	badDigit    = "35260747300005000101550010000000011000000014"
	short       = "3526074730000500010155001000000001100000001"

	ruleLength = "nfeKey.R1"
	ruleSymbol = "nfeKey.R2"
	ruleLayout = "nfeKey.R4"
	ruleCheck  = "nfeKey.R5"
)

// wantError checks that err is a library error of kind, raised by fn with rule (C-ERR-3). It never compares messages.
func wantError(t *testing.T, err error, kind brasilinterface.Kind, fn, rule string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != kind || e.Function != fn || e.Rule != rule {
		t.Fatalf("error = {%s %s %s}, want {%s %s %s}", e.Kind, e.Function, e.Rule, kind, fn, rule)
	}
}

// withLetter is valid with the byte at i replaced by the letter A.
func withLetter(i int) string {
	b := []byte(valid)
	b[i] = 'A'
	return string(b)
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		valid, validSpaced, validAlnum, "35260712abc34501de35550010000000011100000008", validCPF,
		" " + valid + " ",
	} {
		if !nfekey.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "   ", badDigit, short, withLetter(0), withLetter(18), "3526-" + valid[5:],
		"３" + valid[1:], strings.Repeat(" ", 245) + valid,
	} {
		if nfekey.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{valid, validSpaced},
		{validSpaced, validSpaced},
		{validAlnum, "3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008"},
		{badDigit, "3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0014"},
	} {
		got, err := nfekey.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{short, ruleLength},
		{strings.Repeat(" ", 245) + valid, ruleLength},
		{"3526-" + valid[5:], ruleSymbol},
		{withLetter(0), ruleLayout},
		{withLetter(18), ruleLayout},
		{"３" + valid[1:], ruleSymbol},
	} {
		_, err := nfekey.Format(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "nfeKey.format", c.rule)
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{validSpaced, valid},
		{"35260712abc34501de35550010000000011100000008", validAlnum},
		{badDigit, badDigit},
	} {
		got, err := nfekey.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{short, ruleLength},
		{"3526-" + valid[5:], ruleSymbol},
		{withLetter(0), ruleLayout},
	} {
		_, err := nfekey.Parse(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "nfeKey.parse", c.rule)
	}
}

func TestGetInfo(t *testing.T) {
	t.Parallel()
	got, err := nfekey.GetInfo(valid)
	want := nfekey.Info{
		Uf: "35", YearMonth: "2026-07", Issuer: "47300005000101", Model: "55", Series: "001", Number: "000000001",
		EmissionType: "1", NumericCode: "00000001", CheckDigit: "3",
	}
	if err != nil || got != want {
		t.Errorf("GetInfo(valid) = %+v, %v; want %+v", got, err, want)
	}
	got, err = nfekey.GetInfo(validAlnum)
	want = nfekey.Info{
		Uf: "35", YearMonth: "2026-07", Issuer: "12ABC34501DE35", Model: "55", Series: "001", Number: "000000001",
		EmissionType: "1", NumericCode: "10000000", CheckDigit: "8",
	}
	if err != nil || got != want {
		t.Errorf("GetInfo(validAlnum) = %+v, %v; want %+v", got, err, want)
	}
	_, err = nfekey.GetInfo(badDigit)
	wantError(t, err, brasilinterface.KindInvalidCheckDigit, "nfeKey.getInfo", ruleCheck)
	_, err = nfekey.GetInfo("")
	wantError(t, err, brasilinterface.KindInvalidInput, "nfeKey.getInfo", ruleLength)
	_, err = nfekey.GetInfo(withLetter(0))
	wantError(t, err, brasilinterface.KindInvalidInput, "nfeKey.getInfo", ruleLayout)
}
