package cnae_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cnae"
)

const (
	code4929902 = "4929902"
	printed     = "4929-9/02"
	blank       = "   "
	dotted      = "4929.9x2"
	letter      = "4929x02"
	dashes      = "49.29-9-02"
	descPrefix  = "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS"
	dotDash     = "49.29902"
	accented    = "4929É02"
	description = "BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO "
)

var (
	capOK = code4929902 + strings.Repeat(" ", 249)
	capNo = capOK + " "
)

const (
	ruleR1 = "cnae.R1"
	ruleR3 = "cnae.R3"
)

// wantError checks that err is an invalid_input library error raised by fn with rule (C-ERR-3). It never compares
// messages.
func wantError(t *testing.T, err error, fn, rule string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != brasilinterface.KindInvalidInput || e.Function != fn || e.Rule != rule {
		t.Fatalf("error = {%s %s %s}, want {invalid_input %s %s}", e.Kind, e.Function, e.Rule, fn, rule)
	}
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		code4929902, printed, " 4929902 ", "49 29902", "4929 -9/ 02", "4929902\n", "9700500", capOK,
	} {
		if !cnae.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"0111300", "0000000", "", blank, "492990", "49299022", dotDash, dashes, "4929-9-02", "4929-9/0",
		letter, accented, "４９２９９０２", "٤٩٢٩٩٠٢", "4929\n902", dotted, capNo,
	} {
		if cnae.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestGetFound(t *testing.T) {
	t.Parallel()
	for _, v := range []string{code4929902, printed, " 4929902 ", capOK} {
		got, ok := cnae.Get(v)
		if !ok || got.Code != code4929902 || !strings.HasPrefix(got.Description, descPrefix) {
			t.Errorf("Get(%q) = %+v, %v, want code %s and its description", v, got, ok, code4929902)
		}
	}
	got, ok := cnae.Get("5611205")
	if !ok || got.Description != description {
		t.Errorf("Get(5611205) = %+v, %v, want the description with its trailing space", got, ok)
	}
}

func TestGetNone(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		"0111300", "0000000", "", blank, "492990", dotDash, letter, capNo, strings.Repeat("5", 257),
	} {
		if got, ok := cnae.Get(v); ok {
			t.Errorf("Get(%q) = %+v, true, want none", v, got)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{code4929902, printed},
		{"0111301", "0111-3/01"},
		{printed, printed},
		{" 49 29902 ", printed},
		{"0000000", "0000-0/00"},
		{capOK, printed},
	} {
		got, err := cnae.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	const fn = "cnae.format"
	for _, c := range []struct{ in, rule string }{
		{capNo, ruleR1},
		{"492990", ruleR1},
		{"", ruleR1},
		{blank, ruleR1},
		{letter, ruleR1},
		{"4929A-9/02", ruleR1},
		{accented, ruleR3},
		{"４９２９９０２", ruleR3},
		{"4929\n902", ruleR3},
		{dotDash, ruleR3},
		{dashes, ruleR3},
		{"4929-9/0", ruleR3},
		{"4929-902", ruleR3},
		{dotted, ruleR3},
	} {
		_, err := cnae.Format(c.in)
		wantError(t, err, fn, c.rule)
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{code4929902, code4929902},
		{printed, code4929902},
		{"0111-3/01", "0111301"},
		{" 49 29902 ", code4929902},
		{"4929 -9/ 02", code4929902},
		{"0000000", "0000000"},
		{capOK, code4929902},
	} {
		got, err := cnae.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	const fn = "cnae.parse"
	for _, c := range []struct{ in, rule string }{
		{capNo, ruleR1},
		{"492990", ruleR1},
		{"", ruleR1},
		{letter, ruleR1},
		{accented, ruleR3},
		{dashes, ruleR3},
		{"4929-9-02", ruleR3},
		{dotted, ruleR3},
	} {
		_, err := cnae.Parse(c.in)
		wantError(t, err, fn, c.rule)
	}
}
