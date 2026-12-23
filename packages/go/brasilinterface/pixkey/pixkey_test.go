package pixkey_test

import (
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/pixkey"
)

func TestIsValidAcceptsAKeyOfEachType(t *testing.T) {
	t.Parallel()
	valid := []string{
		"+5511987654321", "pix@example.com", "52998224725", "11222333000181", "123e4567-e89b-12d3-a456-426614174000",
	}
	for _, v := range valid {
		if !pixkey.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
}

func TestGetInfoReturnsTheType(t *testing.T) {
	t.Parallel()
	info, err := pixkey.GetInfo("pix@example.com")
	if err != nil || info.Type != "email" {
		t.Errorf("GetInfo = %+v, %v, want email", info, err)
	}
}

func TestGetInfoNamesTheRuleOfAWrongValue(t *testing.T) {
	t.Parallel()
	cases := map[string]string{
		"a@b@c":          "pixKey.R9",
		"52998224726":    "pixKey.R4",
		"+5501987654321": "pixKey.R2",
		"1122233300018a": "pixKey.R5",
		"abc":            "pixKey.R1",
	}
	for v, rule := range cases {
		_, err := pixkey.GetInfo(v)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidInput || lib.Rule != rule {
			t.Errorf("GetInfo(%q) = %v, want invalid_input %s", v, err, rule)
		}
	}
}
