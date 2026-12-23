package licenseplate_test

import (
	"bytes"
	"errors"
	"regexp"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/licenseplate"
)

const (
	legacyPlain   = "ABC1234"
	converted     = "ABC1C34"
	mercosul      = "ABC1D23"
	lowerMercosul = "abc1d23"
	legacyHyphen  = "ABC-1234"
	ruleLength    = "licensePlate.R1"
	ruleLayout    = "licensePlate.R4"
	ruleSymbol    = "licensePlate.R2"
	short         = "ABC123"
	badLayout     = "ABC1DE3"
	scripted      = "ABC3E56"
)

// wantError checks that err is an invalid_input error raised by fn with rule (C-ERR-3). It never compares messages.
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
	for _, v := range []string{mercosul, legacyPlain, legacyHyphen, lowerMercosul, "ABC 1234", converted} {
		if !licenseplate.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{"", short, badLayout, "AB1C234", "ABC/1234", "1BC1D23", "ABC12345"} {
		if licenseplate.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{mercosul, mercosul},
		{lowerMercosul, mercosul},
		{legacyPlain, legacyHyphen},
		{"ABC 1234", legacyHyphen},
	} {
		got, err := licenseplate.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	// Each error names the rule the value breaks: length (R1), a character that is not allowed (R2), a letter that
	// is not ASCII (R3), or letters and digits in neither layout (R4).
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{short, ruleLength},
		{"ABC/1234", ruleSymbol},
		{"ABC#1234", ruleSymbol},
		{"ABC1D2é", "licensePlate.R3"},
		{badLayout, ruleLayout},
		{"AB1C234", ruleLayout},
	} {
		_, err := licenseplate.Format(c.in)
		wantError(t, err, "licensePlate.format", c.rule)
	}
}

func TestGetFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{mercosul, "mercosul"},
		{lowerMercosul, "mercosul"},
		{"ABC1234", "legacy"},
		{legacyHyphen, "legacy"},
	} {
		got, err := licenseplate.GetFormat(c.in)
		if err != nil || got.Format != c.want {
			t.Errorf("GetFormat(%q) = %+v, %v; want format %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{short, ruleLength},
		{badLayout, ruleLayout},
	} {
		_, err := licenseplate.GetFormat(c.in)
		wantError(t, err, "licensePlate.getFormat", c.rule)
	}
}

func TestConvertToMercosul(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"ABC1234", converted},
		{"ABC1034", "ABC1A34"},
		{"ABC1934", "ABC1J34"},
		{legacyHyphen, converted},
		{"abc1234", converted},
		{mercosul, mercosul},
	} {
		got, err := licenseplate.ConvertToMercosul(c.in)
		if err != nil || got != c.want {
			t.Errorf("ConvertToMercosul(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{short, ruleLength},
		{badLayout, ruleLayout},
	} {
		_, err := licenseplate.ConvertToMercosul(c.in)
		wantError(t, err, "licensePlate.convertToMercosul", c.rule)
	}
}

func TestGenerateMercosul(t *testing.T) {
	t.Parallel()
	canonical := regexp.MustCompile(`^[A-Z]{3}\d[A-Z]\d{2}$`)
	for range 200 {
		if v := licenseplate.Generate(); !canonical.MatchString(v) || !licenseplate.IsValid(v) {
			t.Fatalf("Generate() = %q, want a valid Mercosul plate", v)
		}
		if v := licenseplate.Generate(licenseplate.WithFormatted(true)); !canonical.MatchString(v) {
			t.Fatalf("Generate(formatted) = %q, want a Mercosul plate", v)
		}
	}
}

func TestGenerateLegacy(t *testing.T) {
	t.Parallel()
	legacy := licenseplate.WithPlateFormat(licenseplate.PlateFormatLegacy)
	canonical := regexp.MustCompile(`^[A-Z]{3}\d{4}$`)
	masked := regexp.MustCompile(`^[A-Z]{3}-\d{4}$`)
	for range 200 {
		if v := licenseplate.Generate(legacy); !canonical.MatchString(v) || !licenseplate.IsValid(v) {
			t.Fatalf("Generate(legacy) = %q, want a valid legacy plate", v)
		}
		v := licenseplate.Generate(licenseplate.WithFormatted(true), legacy)
		if !masked.MatchString(v) || !licenseplate.IsValid(v) {
			t.Fatalf("Generate(formatted, legacy) = %q, want AAA-1111 that is valid", v)
		}
	}
}

// TestGenerateScripted fixes the draws: each letter slot takes a letter from A and each digit slot a digit from 0,
// so the scripted bytes 0 to 6 give the plate of each format.
func TestGenerateScripted(t *testing.T) {
	t.Parallel()
	script := []byte{0, 1, 2, 3, 4, 5, 6}
	if got := licenseplate.GenerateFrom(bytes.NewReader(script)); got != scripted {
		t.Fatalf("GenerateFrom = %q, want %s", got, scripted)
	}
	if got := licenseplate.GenerateFrom(bytes.NewReader(script), licenseplate.WithFormatted(true)); got != scripted {
		t.Fatalf("GenerateFrom formatted = %q, want %s", got, scripted)
	}
	legacy := licenseplate.WithPlateFormat(licenseplate.PlateFormatLegacy)
	if got := licenseplate.GenerateFrom(bytes.NewReader(script), legacy); got != "ABC3456" {
		t.Fatalf("GenerateFrom legacy = %q, want ABC3456", got)
	}
	formatted := licenseplate.WithFormatted(true)
	if got := licenseplate.GenerateFrom(bytes.NewReader(script), legacy, formatted); got != "ABC-3456" {
		t.Fatalf("GenerateFrom legacy formatted = %q, want ABC-3456", got)
	}
	// The zero PlateFormat is not a format, so it is the default, Mercosul.
	zero := licenseplate.WithPlateFormat(licenseplate.PlateFormat{})
	if got := licenseplate.GenerateFrom(bytes.NewReader(script), zero); got != scripted {
		t.Fatalf("GenerateFrom zero format = %q, want the Mercosul default %s", got, scripted)
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for in, want := range map[string]string{
		mercosul:      mercosul,
		lowerMercosul: mercosul,
		legacyHyphen:  legacyPlain,
	} {
		got, err := licenseplate.Parse(in)
		if err != nil || got != want {
			t.Errorf("Parse(%q) = %q, %v; want %q", in, got, err, want)
		}
	}
}

func TestParseNamesTheRule(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, rule string }{
		{short, ruleLength},
		{"ABC12345", ruleLength},
		{"ABÇ!D23", ruleSymbol},
		{"abc 12", ruleLength},
		{strings.Repeat("A", 257), ruleLength},
		{"ABC123é", "licensePlate.R3"},
		{badLayout, ruleLayout},
		{"1BC1D23", ruleLayout},
	} {
		_, err := licenseplate.Parse(c.in)
		wantError(t, err, "licensePlate.parse", c.rule)
	}
}
