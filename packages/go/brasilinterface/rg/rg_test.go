package rg_test

import (
	"bytes"
	"errors"
	"regexp"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/rg"
)

// Values the tests repeat, so a typo shows in one place.
const (
	spValid = "12.030.001-1"
	spWrong = "12.030.001-2"
	spX     = "24.598.98X-1"
	padded  = " sp "
	rjValid = "2.799.811-1"
	mgValid = "M27998111"
	ruleR2  = "rg.R2"
	ruleR4  = "rg.R4"
	ruleR6  = "rg.R6"
	ruleR8  = "rg.R8"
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

// isValid calls IsValid and fails the test on an error.
func isValid(t *testing.T, value, uf string, opts ...rg.IsValidOption) bool {
	t.Helper()
	ok, err := rg.IsValid(value, uf, opts...)
	if err != nil {
		t.Fatalf("IsValid(%q, %q) error: %v", value, uf, err)
	}
	return ok
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ value, uf string }{
		{spValid, "SP"},
		{"120300011", "SP"},
		{" 12.030.001-1 ", "SP"},
		{spValid, padded},
		{"24.598.981-X", "SP"},
		{"24.598.981-x", "SP"},
		{"24.598.973-0", "SP"},
		{"12.345.678-2", "SP"},
		{rjValid, "RJ"},
		{"27998111", "RJ"},
		{"1.234.567-4", "RJ"},
		{mgValid, "MG"},
		{"27998111", "MG"},
		{"m27998111", "MG"},
	} {
		if !isValid(t, c.value, c.uf) {
			t.Errorf("IsValid(%q, %q) = false, want true", c.value, c.uf)
		}
	}
	for _, c := range []struct{ value, uf string }{
		{"24.598.981-1", "SP"}, // check digit wrong
		{spX, "SP"},            // X in the body
		{"1234567X1", "SP"},    // a letter in the digits
		{"12/030/001-1", "SP"}, // a slash is not a separator here
		{"12030001", "SP"},     // too short
		{"1203000111", "SP"},   // too long
		{"2.799.811-2", "RJ"},  // check digit wrong
		{"2799811X", "RJ"},     // a letter
		{"2799811", "RJ"},      // too short
		{"M27998112", "MG"},    // check digit wrong
		{"M2799811", "MG"},     // too short
		{"MM1234567", "MG"},    // a second M
		{"", "SP"}, {"", "RJ"}, {"", "MG"},
	} {
		if isValid(t, c.value, c.uf) {
			t.Errorf("IsValid(%q, %q) = true, want false", c.value, c.uf)
		}
	}
}

func TestIsValidCheckDigitOff(t *testing.T) {
	t.Parallel()
	off := rg.WithCheckDigit(false)
	for _, c := range []struct {
		value, uf string
		want      bool
	}{
		{spWrong, "SP", true},      // the check digit is not read
		{"1234567890", "RS", true}, // shape only for another UF
		{"AB-12 cd", "AM", true},   // letters are fine for another UF
		{"", "RS", false},
		{"A/B", "RS", false},
		{"ÀB1", "RS", false},
		{"2799811-2", "RJ", true},
		{"M27998112", "MG", true},
		{spX, "SP", false},
	} {
		if got := isValid(t, c.value, c.uf, off); got != c.want {
			t.Errorf("IsValid(%q, %q, checkDigit false) = %v, want %v", c.value, c.uf, got, c.want)
		}
	}
}

func TestIsValidOverLongIsFalse(t *testing.T) {
	t.Parallel()
	// The cap counts the raw input (C-NORM-8), so 257 letters are not a value even for a UF with no length rule.
	if isValid(t, strings.Repeat("A", 257), "RS", rg.WithCheckDigit(false)) {
		t.Error("IsValid(over 256 code points) = true, want false")
	}
}

func TestIsValidErrors(t *testing.T) {
	t.Parallel()
	_, err := rg.IsValid(spValid, "XX")
	wantError(t, err, brasilinterface.KindInvalidArgument, "rg.isValid", "C-NORM-9")
	_, err = rg.IsValid(spValid, "XX", rg.WithCheckDigit(false))
	wantError(t, err, brasilinterface.KindInvalidArgument, "rg.isValid", "C-NORM-9")
	// The UF is checked before the value, and the check digit rule before the value (C-SIG-12).
	// The check digit is on by default (DEC-101) and when asked for, so RS is unsupported either way.
	_, err = rg.IsValid("", "RS")
	wantError(t, err, brasilinterface.KindUnsupported, "rg.isValid", "rg.R9")
	_, err = rg.IsValid("1234567890", "RS", rg.WithCheckDigit(true))
	wantError(t, err, brasilinterface.KindUnsupported, "rg.isValid", "rg.R9")
	_, err = rg.IsValid("", "XX")
	wantError(t, err, brasilinterface.KindInvalidArgument, "rg.isValid", "C-NORM-9")
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ value, uf, want string }{
		{"120300011", "SP", spValid},
		{"24.598.981-x", "SP", "24.598.981-X"},
		{spWrong, "SP", spWrong}, // the check digit is not checked
		{"2799811-1", "RJ", rjValid},
		{"27998111", "MG", mgValid},
		{"m27998111", "MG", mgValid},
		{"1234567890", "RS", "1234567890"},
		{"ab-12", "AM", "AB12"},
		{spValid, padded, spValid},
	} {
		got, err := rg.Format(c.value, c.uf)
		if err != nil || got != c.want {
			t.Errorf("Format(%q, %q) = %q, %v; want %q", c.value, c.uf, got, err, c.want)
		}
	}
	for _, c := range []struct{ value, uf, rule string }{
		{spX, "SP", ruleR2},
		{"1234567X1", "SP", ruleR2},
		{"2.799.811", "RJ", ruleR4},
		{"M2799811", "MG", ruleR6},
		{"", "MG", ruleR6},
		{"ab/12", "RS", ruleR8},
		{"", "RS", ruleR8},
	} {
		_, err := rg.Format(c.value, c.uf)
		wantError(t, err, brasilinterface.KindInvalidInput, "rg.format", c.rule)
	}
	_, err := rg.Format("", "XX")
	wantError(t, err, brasilinterface.KindInvalidArgument, "rg.format", "C-NORM-9")
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ value, uf, want string }{
		{spValid, "SP", "120300011"},
		{rjValid, "RJ", "27998111"},
		{"27998111", "MG", mgValid},
		{"1234567890", "RS", "1234567890"},
		{spWrong, padded, "120300012"},
	} {
		got, err := rg.Parse(c.value, c.uf)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q, %q) = %q, %v; want %q", c.value, c.uf, got, err, c.want)
		}
	}
	for _, c := range []struct{ value, uf, rule string }{
		{spX, "SP", ruleR2},
		{"2.799.811", "RJ", ruleR4},
		{"", "MG", ruleR6},
		{"", "RS", ruleR8},
	} {
		_, err := rg.Parse(c.value, c.uf)
		wantError(t, err, brasilinterface.KindInvalidInput, "rg.parse", c.rule)
	}
	_, err := rg.Parse(spValid, "XX")
	wantError(t, err, brasilinterface.KindInvalidArgument, "rg.parse", "C-NORM-9")
}

func TestGenerate(t *testing.T) {
	t.Parallel()
	testGenerateCanonical(t)
	for _, uf := range []string{"SP", "RJ", "MG"} {
		testGenerateFormatted(t, uf)
	}
	v, err := rg.Generate(rg.WithUf("mg"))
	if err != nil || !mgCanonical.MatchString(v) {
		t.Fatalf("Generate(mg) = %q, %v, want an MG value", v, err)
	}
}

// testGenerateCanonical checks that random values, of a UF picked at random, are canonical and valid for their UF.
func testGenerateCanonical(t *testing.T) {
	t.Helper()
	for range 200 {
		v, err := rg.Generate()
		if err != nil || !canonical.MatchString(v) {
			t.Fatalf("Generate() = %q, %v, want a canonical SP, RJ or MG value", v, err)
		}
		if !isValid(t, v, ufOf(v)) {
			t.Fatalf("Generate() = %q is not valid for its UF", v)
		}
	}
}

// testGenerateFormatted checks that the masked values of uf match its mask and are valid.
func testGenerateFormatted(t *testing.T, uf string) {
	t.Helper()
	for range 50 {
		v, err := rg.Generate(rg.WithUf(uf), rg.WithFormatted(true))
		if err != nil || !masks[uf].MatchString(v) || !isValid(t, v, uf) {
			t.Fatalf("Generate(%s, formatted) = %q, %v, want a valid %s value", uf, v, err, uf)
		}
	}
}

var (
	canonical   = regexp.MustCompile(`^(\d{8}[0-9X]|\d{8}|M\d{8})$`)
	mgCanonical = regexp.MustCompile(`^M\d{8}$`)
	masks       = map[string]*regexp.Regexp{
		"SP": regexp.MustCompile(`^\d{2}\.\d{3}\.\d{3}-[0-9X]$`),
		"RJ": regexp.MustCompile(`^\d\.\d{3}\.\d{3}-\d$`),
		"MG": mgCanonical,
	}
)

// ufOf is the UF a canonical value of Generate belongs to: an M is MG, 9 characters is SP, else RJ.
func ufOf(v string) string {
	switch {
	case strings.HasPrefix(v, "M"):
		return "MG"
	case len(v) == 9:
		return "SP"
	default:
		return "RJ"
	}
}

// TestGenerateScripted fixes the draws. The first byte picks the UF when none is given: 0 is SP, 1 is RJ, 2 is MG.
func TestGenerateScripted(t *testing.T) {
	t.Parallel()
	digits := []byte{0, 1, 2, 3, 4, 5, 6, 7}
	cases := []struct {
		name string
		in   []byte
		opts []rg.GenerateOption
		want string
	}{
		{"SP drawn", append([]byte{0}, digits...), nil, "012345672"},
		{"SP formatted", append([]byte{0}, digits...), []rg.GenerateOption{rg.WithFormatted(true)}, "01.234.567-2"},
		{"RJ drawn", append([]byte{1}, digits[:7]...), nil, "01234566"},
		{"RJ formatted", append([]byte{1}, digits[:7]...), []rg.GenerateOption{rg.WithFormatted(true)}, "0.123.456-6"},
		{"MG drawn", append([]byte{2}, digits[:7]...), nil, "M01234566"},
		{"MG formatted", append([]byte{2}, digits[:7]...), []rg.GenerateOption{rg.WithFormatted(true)}, "M01234566"},
		{"uf given, no pick drawn", digits, []rg.GenerateOption{rg.WithUf("sp")}, "012345672"},
	}
	for _, c := range cases {
		got, err := rg.GenerateFrom(bytes.NewReader(c.in), c.opts...)
		if err != nil || got != c.want {
			t.Errorf("%s: GenerateFrom = %q, %v; want %q", c.name, got, err, c.want)
		}
	}
}

func TestGenerateErrors(t *testing.T) {
	t.Parallel()
	_, err := rg.Generate(rg.WithUf("XX"))
	wantError(t, err, brasilinterface.KindInvalidArgument, "rg.generate", "C-NORM-9")
	_, err = rg.Generate(rg.WithUf("RS"))
	wantError(t, err, brasilinterface.KindUnsupported, "rg.generate", "rg.R10")
	_, err = rg.GenerateFrom(bytes.NewReader(nil), rg.WithUf("AM"))
	wantError(t, err, brasilinterface.KindUnsupported, "rg.generate", "rg.R10")
}
