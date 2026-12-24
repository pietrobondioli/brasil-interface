package brasilapi

import (
	"encoding/json"
	"testing"
)

// A missing key is upstream, and null is null (C-ERR-2). Every branch of the readers, and the nil records, are here
// because the shared cases do not reach them.
func TestOptionalIntegerReadsMissingNullAndWrongValues(t *testing.T) {
	t.Parallel()
	if _, ok := optInt(nil); ok {
		t.Error("a missing integer is not null")
	}
	if v, ok := optInt(json.RawMessage("null")); !ok || v != nil {
		t.Errorf("null integer = %v, %v; want nil, true", v, ok)
	}
	if v, ok := optInt(json.RawMessage("7")); !ok || v == nil || *v != 7 {
		t.Errorf("integer 7 = %v, %v", v, ok)
	}
}

func TestOptionalIntegerRefusesWrongValues(t *testing.T) {
	t.Parallel()
	for _, raw := range []string{`"7"`, "1.5", "9007199254740992", "-9007199254740992"} {
		if _, ok := optInt(json.RawMessage(raw)); ok {
			t.Errorf("integer %s is accepted; want upstream", raw)
		}
	}
}

func TestOptionalTextReadsMissingNullAndWrongValues(t *testing.T) {
	t.Parallel()
	if _, ok := optString(nil); ok {
		t.Error("a missing text is not null")
	}
	if v, ok := optString(json.RawMessage("null")); !ok || v != nil {
		t.Errorf("null text = %v, %v; want nil, true", v, ok)
	}
	if v, ok := optString(json.RawMessage(`"x"`)); !ok || v == nil || *v != "x" {
		t.Errorf("text x = %v, %v", v, ok)
	}
	if _, ok := optString(json.RawMessage("5")); ok {
		t.Error("a number is accepted as text; want upstream")
	}
}

func TestNilRecordsAreRefused(t *testing.T) {
	t.Parallel()
	if _, ok := cnpjOf(nil); ok {
		t.Error("a null CNPJ record is accepted")
	}
	if _, ok := isbnOf(nil); ok {
		t.Error("a null ISBN record is accepted")
	}
}
