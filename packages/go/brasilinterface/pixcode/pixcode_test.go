package pixcode_test

import (
	"errors"
	"fmt"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/pixcode"
)

const pixKeyTest = "a@b.com"

// tlv is one field: ID, two-digit length, value.
func tlv(id, value string) string {
	return fmt.Sprintf("%s%02d%s", id, len(value), value)
}

// ptr is a pointer to s, for an optional field.
func ptr(s string) *string {
	return &s
}

// payload is a payload with the fields mid between the fixed ones. Its CRC is 0000: the shape is checked before
// the CRC, so a shape test does not need the right one.
func payload(mid string) string {
	return tlv("00", "01") + mid + tlv("52", "0000") + tlv("53", "986") + tlv("58", "BR") +
		tlv("59", "Fulano") + tlv("60", "Brasilia") + tlv("62", tlv("05", "***")) + "6304" + "0000"
}

// withTemplate is a payload with one template, in field 26.
func withTemplate(template string) string {
	return payload(tlv("26", template))
}

// pix is a Pix template with a key, and extra fields after it.
func pix(extra ...string) string {
	return tlv("00", "br.gov.bcb.pix") + tlv("01", pixKeyTest) + strings.Join(extra, "")
}

func kindOf(err error) brasilinterface.Kind {
	var e *brasilinterface.Error
	if errors.As(err, &e) {
		return e.Kind
	}
	return ""
}

func TestBuiltCodeReadsBack(t *testing.T) {
	t.Parallel()
	code, err := pixcode.Build(pixcode.Input{
		PixKey:       pixKeyTest,
		MerchantName: "Fulano",
		MerchantCity: "Brasilia",
		Amount:       ptr("10.50"),
		Txid:         ptr("A1"),
		Description:  ptr("Conta"),
	})
	if err != nil || !pixcode.IsValid(code) {
		t.Fatalf("Build = %q, %v; want a valid code", code, err)
	}
	info, err := pixcode.GetInfo(code)
	if err != nil || info.Txid != "A1" || *info.PixKey != pixKeyTest || *info.Amount != "10.50" {
		t.Fatalf("GetInfo = %+v, %v", info, err)
	}
}

func TestBuildRefusesAFieldOutsideItsRule(t *testing.T) {
	t.Parallel()
	valid := pixcode.Input{PixKey: pixKeyTest, MerchantName: "Fulano", MerchantCity: "Brasilia"}
	cases := map[string]func(*pixcode.Input){
		"key with a space":       func(i *pixcode.Input) { i.PixKey = "a b" },
		"empty name":             func(i *pixcode.Input) { i.MerchantName = "" },
		"long city":              func(i *pixcode.Input) { i.MerchantCity = strings.Repeat("A", 16) },
		"bad amount":             func(i *pixcode.Input) { i.Amount = ptr("01") },
		"bad txid":               func(i *pixcode.Input) { i.Txid = ptr("a-b") },
		"long description":       func(i *pixcode.Input) { i.Description = ptr(strings.Repeat("d", 73)) },
		"control in city":        func(i *pixcode.Input) { i.MerchantCity = "Bra\x01silia" },
		"control in description": func(i *pixcode.Input) { i.Description = ptr("a\x01b") },
		"template too long": func(i *pixcode.Input) {
			i.PixKey, i.Description = strings.Repeat("k", 60), ptr(strings.Repeat("d", 30))
		},
	}
	for name, change := range cases {
		in := valid
		change(&in)
		if _, err := pixcode.Build(in); kindOf(err) != brasilinterface.KindInvalidArgument {
			t.Errorf("%s: Build error = %v, want invalid_argument", name, err)
		}
	}
}

func TestGetInfoRefusesABadLayout(t *testing.T) {
	t.Parallel()
	base := withTemplate(pix())
	cases := map[string]string{
		"template without field 00": withTemplate(tlv("01", pixKeyTest)),
		"two Pix templates":         payload(tlv("26", pix()) + tlv("27", pix())),
		"no key and no URL":         withTemplate(tlv("00", "br.gov.bcb.pix")),
		"key over 77 characters":    withTemplate(tlv("00", "br.gov.bcb.pix") + tlv("01", strings.Repeat("k", 78))),
		"description over 72":       withTemplate(pix(tlv("02", strings.Repeat("d", 73)))),
		"URL with a scheme":         withTemplate(tlv("00", "br.gov.bcb.pix") + tlv("25", "https://x")),
		"template with a bad field": withTemplate(pix() + "0"),
		"non-printable character":   base + "\x01",
		"over 512 characters":       strings.Repeat("A", 513),
		"62 with a bad inner field": strings.Replace(base, tlv("62", tlv("05", "***")), "6202"+"0X", 1),
		"63 is not four characters": base[:len(base)-8] + "6302AB",
		"last field is not the CRC": base + tlv("99", "x"),
	}
	for name, code := range cases {
		if _, err := pixcode.GetInfo(code); kindOf(err) != brasilinterface.KindInvalidInput {
			t.Errorf("%s: GetInfo error = %v, want invalid_input", name, err)
		}
	}
}

func TestGetInfoReadsAURLWithoutAScheme(t *testing.T) {
	t.Parallel()
	for _, url := range []string{"1ab://x", "a b://x", "://x", "example.com/pix"} {
		code := withTemplate(tlv("00", "br.gov.bcb.pix") + tlv("25", url))
		// The layout is right, so only the CRC is wrong.
		if _, err := pixcode.GetInfo(code); kindOf(err) != brasilinterface.KindInvalidCheckDigit {
			t.Errorf("URL %q: GetInfo error = %v, want invalid_check_digit", url, err)
		}
	}
}

// A payload that is not valid UTF-8 is not a value (C-NORM-1): the length rule, as in Ruby, Elixir and PHP.
func TestGetInfoRefusesInvalidUTF8AsR1(t *testing.T) {
	t.Parallel()
	for _, code := range []string{withTemplate(pix()) + "\xff", "\xc3" + withTemplate(pix())} {
		if _, err := pixcode.GetInfo(code); ruleOfError(t, err) != "pixCode.R1" {
			t.Errorf("GetInfo(%q) rule = %s, want pixCode.R1", code, ruleOfError(t, err))
		}
	}
}

func ruleOfError(t *testing.T, err error) string {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	return e.Rule
}
