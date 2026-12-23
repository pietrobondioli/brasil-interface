package phone_test

import (
	"bytes"
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/phone"
)

// Values the tests repeat.
const (
	mobileMasked = "11 99999-9999"
	plusMobile   = "+55 11 99999-9999"
)

// wantInvalidInput fails the test unless err is invalid_input for fn, naming rule.
func wantInvalidInput(t *testing.T, err error, fn, rule string) {
	t.Helper()
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) {
		t.Fatalf("error = %v, want a *brasilinterface.Error", err)
	}
	if lib.Kind != brasilinterface.KindInvalidInput || lib.Rule != rule || lib.Function != fn {
		t.Errorf("error = %+v, want invalid_input %s for %s", lib, rule, fn)
	}
	if !strings.HasPrefix(lib.Message, fn+": ") {
		t.Errorf("message = %q, want it to start with %s", lib.Message, fn)
	}
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"11 3333-3333", "(11) 99999-9999", " 11999999999 ", "1133333333", "27 2222-2222"} {
		if !phone.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "1133333", "+5511999999999", plusMobile, "1199999999", "11 66666-6666",
		"00 33333333", "11 1111-1111", "１１ 3333-3333", strings.Repeat("1", 257),
	} {
		if phone.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	got, err := phone.Format("1133333333")
	if err != nil || got != "11 3333-3333" {
		t.Fatalf("Format(fixed) = %q, %v", got, err)
	}
	got, err = phone.Format("(11) 99999-9999")
	if err != nil || got != mobileMasked {
		t.Fatalf("Format(mobile) = %q, %v", got, err)
	}
	// Format checks the shape and the subscriber rule, not the DDD (phone.R10).
	got, err = phone.Format("00 3333-3333")
	if err != nil || got != "00 3333-3333" {
		t.Fatalf("Format(unknown DDD) = %q, %v; want it formatted", got, err)
	}
}

func TestFormatNamesTheRule(t *testing.T) {
	t.Parallel()
	for _, tc := range []struct{ value, rule string }{
		{plusMobile, "phone.R2"},
		{"1133333", "phone.R1"},
		{strings.Repeat("1", 257), "phone.R1"},
		{"11 66666-6666", "phone.R4"},
		{"1199999999", "phone.R5"},
	} {
		_, err := phone.Format(tc.value)
		wantInvalidInput(t, err, "phone.format", tc.rule)
	}
}

func TestRemoveInternationalDialingCode(t *testing.T) {
	t.Parallel()
	for in, want := range map[string]string{
		plusMobile:              mobileMasked,
		"+55 (11) 99999-9999":   "(11) 99999-9999",
		"+5511999999999":        "11999999999",
		"  +55 11 99999-9999  ": mobileMasked,
		"55 3333-3333":          "55 3333-3333",
		mobileMasked:            mobileMasked,
		"+1 (2)99999-9999":      "+1 (2)99999-9999",
	} {
		got, err := phone.RemoveInternationalDialingCode(in)
		if err != nil || got != want {
			t.Errorf("RemoveInternationalDialingCode(%q) = %q, %v; want %q", in, got, err, want)
		}
	}
}

func TestRemoveInternationalDialingCodeRaisesR9(t *testing.T) {
	t.Parallel()
	for _, in := range []string{"", "   ", "+55", "  +55 \t ", strings.Repeat("1", 257)} {
		_, err := phone.RemoveInternationalDialingCode(in)
		wantInvalidInput(t, err, "phone.removeInternationalDialingCode", "phone.R9")
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		if v := phone.Generate(); len(v) != 11 || !phone.IsValid(v) {
			t.Fatalf("Generate() = %q, not a valid 11-digit number", v)
		}
		if v := phone.Generate(phone.WithFormatted(true)); len(v) != 13 || !phone.IsValid(v) {
			t.Fatalf("Generate(WithFormatted) = %q, not a valid masked number", v)
		}
	}
}

// TestGenerateRedrawsAnOutOfTableDDD scripts the draws: 99 is past the 67 DDDs and is redrawn; 00 is the first
// DDD in the table, 11 (SP). The subscriber is 9 and eight zeros.
func TestGenerateRedrawsAnOutOfTableDDD(t *testing.T) {
	t.Parallel()
	script := []byte{9, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}
	if got := phone.GenerateFrom(bytes.NewReader(script)); got != "11900000000" {
		t.Fatalf("GenerateFrom = %q, want 11900000000", got)
	}
	if got := phone.GenerateFrom(bytes.NewReader(script), phone.WithFormatted(true)); got != "11 90000-0000" {
		t.Fatalf("GenerateFrom(WithFormatted) = %q, want 11 90000-0000", got)
	}
}

func TestIsValidLandlineAndMobile(t *testing.T) {
	t.Parallel()
	for _, tc := range []struct {
		value            string
		landline, mobile bool
	}{
		{"1133333333", true, false},
		{"(11) 3333-3333", true, false},
		{mobileMasked, false, true},
		{"11999999999", false, true},
		{"", false, false},
		{"1199999999", false, false},
		{"11 55555-5555", false, false},
		{"00 33333333", false, false},
		{plusMobile, false, false},
	} {
		if phone.IsValidLandline(tc.value) != tc.landline || phone.IsValidMobile(tc.value) != tc.mobile {
			t.Errorf("IsValidLandline/IsValidMobile(%q) want %v/%v", tc.value, tc.landline, tc.mobile)
		}
	}
}

func TestIsValidService(t *testing.T) {
	t.Parallel()
	for _, v := range []string{
		"3001234567", "303 123-4567", "(500) 123-4567", "8001234567", "900 1234567", "\n3001234567\n",
	} {
		if !phone.IsValidService(v) {
			t.Errorf("IsValidService(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "300123456", "30012345678", "03001234567", "1001234567", "3011234567", "11 4444-4444",
		"+3001234567", "190",
	} {
		if phone.IsValidService(v) {
			t.Errorf("IsValidService(%q) = true, want false", v)
		}
	}
}

func TestParse(t *testing.T) {
	t.Parallel()
	for in, want := range map[string]string{
		"11 4444-4444":    "1144444444",
		"(11) 98888-8888": "11988888888",
		"11-4444-4444":    "1144444444",
		" 11 4444-4444 ":  "1144444444",
		"10 3333-3333":    "1033333333", // no DDD check (phone.R11)
	} {
		got, err := phone.Parse(in)
		if err != nil || got != want {
			t.Errorf("Parse(%q) = %q, %v; want %q", in, got, err, want)
		}
	}
}

func TestParseNamesTheRule(t *testing.T) {
	t.Parallel()
	for _, tc := range []struct{ value, rule string }{
		{plusMobile, "phone.R2"},
		{"11 55555-5555", "phone.R4"},
		{"1199999999", "phone.R5"},
	} {
		_, err := phone.Parse(tc.value)
		wantInvalidInput(t, err, "phone.parse", tc.rule)
	}
}
