package certidao_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/certidao"
)

const (
	cnm    = "1234562000000188"
	masked = "123456.2.0000001-88"
	badDD  = "123456.2.0000001-87"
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

func TestFormatBuildsTheMask(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{cnm, masked},
		{masked, masked},
		{" " + masked + "\n", masked},
		{badDD, badDD},
	} {
		got, err := certidao.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
}

func TestParseReturnsTheSixteenDigits(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{masked, cnm},
		{" " + cnm + "\n", cnm},
		{badDD, "1234562000000187"},
	} {
		got, err := certidao.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
}

func TestGetInfoGivesTheFourFields(t *testing.T) {
	t.Parallel()
	want := certidao.Info{CNS: "123456", Book: "2", Number: "0000001", CheckDigits: "88"}
	for _, v := range []string{masked, cnm} {
		got, err := certidao.GetInfo(v)
		if err != nil || got != want {
			t.Errorf("GetInfo(%q) = %+v, %v; want %+v", v, got, err, want)
		}
	}
}

func TestGetInfoRefusesADDThatR4DoesNotGive(t *testing.T) {
	t.Parallel()
	_, err := certidao.GetInfo(badDD)
	wantError(t, err, brasilinterface.KindInvalidCheckDigit, "certidao.getInfo", "certidao.R4")
}

func TestGetInfoGivesNinetyEightNotZeroOne(t *testing.T) {
	t.Parallel()
	_, err := certidao.GetInfo("970000.2.0000042-01")
	wantError(t, err, brasilinterface.KindInvalidCheckDigit, "certidao.getInfo", "certidao.R4")
	got, err := certidao.GetInfo("970000.2.0000042-98")
	if err != nil || got.CheckDigits != "98" {
		t.Fatalf("GetInfo(970000.2.0000042-98) = %+v, %v; want check digits 98", got, err)
	}
}

func TestGetInfoChecksTheShapeBeforeTheCheckDigits(t *testing.T) {
	t.Parallel()
	_, err := certidao.GetInfo("123456.4.0000001-87")
	wantError(t, err, brasilinterface.KindInvalidInput, "certidao.getInfo", "certidao.R3")
}

func TestASeparatorInAnotherPlaceIsR2(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		"1234.56.2000000188", "123456/2/0000001-88", "123456.2.0000001 88", "123456.2.000001-88", "123456.2.0000001-8",
	} {
		_, err := certidao.Format(v)
		wantError(t, err, brasilinterface.KindInvalidInput, "certidao.format", "certidao.R2")
	}
}

func TestNonASCIIDigitIsR2(t *testing.T) {
	t.Parallel()
	_, err := certidao.Parse("12345620000001\u0661\u0661")
	wantError(t, err, brasilinterface.KindInvalidInput, "certidao.parse", "certidao.R2")
}

func TestABookOtherThanTwoOrThreeIsR3(t *testing.T) {
	t.Parallel()
	_, err := certidao.Format("123456.4.0000001-88")
	wantError(t, err, brasilinterface.KindInvalidInput, "certidao.format", "certidao.R3")
	_, err = certidao.Parse("1234564000000188")
	wantError(t, err, brasilinterface.KindInvalidInput, "certidao.parse", "certidao.R3")
}

func TestAWrongLengthOrALetterIsR1(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		"", "1234562", "12345620000001AB", strings.Repeat("1", 300),
	} {
		_, err := certidao.Parse(v)
		wantError(t, err, brasilinterface.KindInvalidInput, "certidao.parse", "certidao.R1")
	}
}
