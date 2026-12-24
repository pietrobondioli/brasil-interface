package nfsekey_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/nfsekey"
)

const (
	valid       = "35503082299999999000191000000000012326100000045674"
	validSpaced = "3550308 2299999999000 191000000000012326100000045674"
	validCNPJ   = "35503082212ABC34501DE350000000000001260700001A1B23"
	validCPF    = "355030821000600000000600000000000001260700001A1B22"
	badDigit    = "31062001251235800000112230000000173023019580208160"
	badZeros    = "355030821123600000000600000000000001260700001A1B20"
	short       = "3550308229999999900019100000000001232610000004567"

	ruleLength = "nfseKey.R1"
	ruleSymbol = "nfseKey.R2"
	ruleLayout = "nfseKey.R4"
	ruleFed    = "nfseKey.R5"
	ruleCheck  = "nfseKey.R8"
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

// with returns s with the byte at i replaced by c.
func with(s string, i int, c byte) string {
	b := []byte(s)
	b[i] = c
	return string(b)
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		valid, validSpaced, validCNPJ, validCPF, "35503082212abc34501de350000000000001260700001a1b23",
		" " + valid + " ",
	} {
		if !nfsekey.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "   ", badDigit, badZeros, "NFS" + valid, short,
		with(validCPF, 12, 'A'), with(valid, 0, 'A'), with(valid, 21, 'A'), with(valid, 49, 'A'),
		"3550-" + valid[4:], strings.Repeat(" ", 245) + valid,
	} {
		if nfsekey.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{valid, valid},
		{validSpaced, valid},
		{validCNPJ, validCNPJ},
		{"35503082212abc34501de350000000000001260700001a1b23", validCNPJ},
		{badDigit, badDigit},
	} {
		got, err := nfsekey.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{short, ruleLength},
		{"NFS" + valid, ruleLength},
		{"3550-" + valid[4:], ruleSymbol},
		{with(valid, 0, 'A'), ruleLayout},
		{with(valid, 21, 'A'), ruleLayout},
		{with(valid, 49, 'A'), ruleLayout},
		{with(valid, 8, 'A'), ruleLayout},
		{with(valid, 8, '3'), ruleFed},
		{badZeros, ruleFed},
		{with(validCPF, 12, 'A'), ruleFed},
	} {
		_, err := nfsekey.Parse(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "nfseKey.parse", c.rule)
	}
}

func TestGetInfo(t *testing.T) {
	t.Parallel()
	got, err := nfsekey.GetInfo(valid)
	want := nfsekey.Info{
		MunicipalityCode: "3550308", Environment: "2", FederalIdKind: "2", FederalId: "99999999000191",
		Number: "0000000000123", YearMonth: "2026-10", Series: "00000", RandomCode: "4567", CheckDigit: "4",
	}
	if err != nil || got != want {
		t.Errorf("GetInfo(valid) = %+v, %v; want %+v", got, err, want)
	}
	got, err = nfsekey.GetInfo(validCNPJ)
	want = nfsekey.Info{
		MunicipalityCode: "3550308", Environment: "2", FederalIdKind: "2", FederalId: "12ABC34501DE35",
		Number: "0000000000001", YearMonth: "2026-07", Series: "00001", RandomCode: "A1B2", CheckDigit: "3",
	}
	if err != nil || got != want {
		t.Errorf("GetInfo(validCNPJ) = %+v, %v; want %+v", got, err, want)
	}
	_, err = nfsekey.GetInfo(badDigit)
	wantError(t, err, brasilinterface.KindInvalidCheckDigit, "nfseKey.getInfo", ruleCheck)
	_, err = nfsekey.GetInfo("")
	wantError(t, err, brasilinterface.KindInvalidInput, "nfseKey.getInfo", ruleLength)
	_, err = nfsekey.GetInfo(badZeros)
	wantError(t, err, brasilinterface.KindInvalidInput, "nfseKey.getInfo", ruleFed)
}
