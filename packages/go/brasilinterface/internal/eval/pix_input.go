package eval

import (
	"bytes"
	"encoding/json"
	"errors"
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/pixcode"
)

// pixFields are the fields of pixCode.build in the spec's order. The first three are required.
var pixFields = []string{"pixKey", "merchantName", "merchantCity", "amount", "txid", "description"}

// rulePixField is the rule of a required field that is missing, a field that is null when it is required, and a
// field that is not text (pixCode.R34).
const rulePixField = "pixCode.R34"

// pixInput is the record of pixCode.build, each field raw, so a missing field, a null and a wrong type can be told
// apart. A missing field is an empty raw.
type pixInput struct {
	PixKey       json.RawMessage `json:"pixKey"`
	MerchantName json.RawMessage `json:"merchantName"`
	MerchantCity json.RawMessage `json:"merchantCity"`
	Amount       json.RawMessage `json:"amount"`
	Txid         json.RawMessage `json:"txid"`
	Description  json.RawMessage `json:"description"`
}

// argPixInput is argument i, the record of pixCode.build. The checks run in the spec's order: a key the record does
// not declare is C-OPT-1, a required field missing is R34, then the first field that is null (when required) or not
// text is R34. A library rule on an earlier field still wins over that R34, so the answer is the first failing field.
func argPixInput(a []any, i int) (pixcode.Input, error) {
	if i >= len(a) {
		return pixcode.Input{}, errors.New("missing argument")
	}
	if _, ok := a[i].(map[string]any); !ok {
		return pixcode.Input{}, invalidArgError{field: "fields", rule: rulePixField, message: "fields is not an object"}
	}
	raw, err := pixRecord(a[i])
	if err != nil {
		return pixcode.Input{}, err
	}
	values := []json.RawMessage{raw.PixKey, raw.MerchantName, raw.MerchantCity, raw.Amount, raw.Txid, raw.Description}
	if err := requiredPixFields(values); err != nil {
		return pixcode.Input{}, err
	}
	text, first := pixTexts(values)
	in := pixcode.Input{
		PixKey: orEmpty(text[0]), MerchantName: orEmpty(text[1]), MerchantCity: orEmpty(text[2]),
		Amount: text[3], Txid: text[4], Description: text[5],
	}
	if first < 0 {
		return in, nil
	}
	if err := libraryFirst(in, first); err != nil {
		return in, err
	}
	return in, invalidArgError{field: pixFields[first], rule: rulePixField, message: "bad " + pixFields[first]}
}

// pixRecord decodes the record, which came from JSON. The only refusal is a key the record does not declare.
func pixRecord(v any) (pixInput, error) {
	b, _ := json.Marshal(v) // v came from JSON, so it always marshals
	dec := json.NewDecoder(bytes.NewReader(b))
	dec.DisallowUnknownFields()
	var raw pixInput
	if err := dec.Decode(&raw); err != nil {
		return raw, invalidArgError{field: unknownField(err), rule: ruleUnknownOption, message: "unknown field"}
	}
	return raw, nil
}

// requiredPixFields is R34 on the first required field that is absent.
func requiredPixFields(values []json.RawMessage) error {
	for k := range 3 {
		if len(values[k]) == 0 {
			return invalidArgError{field: pixFields[k], rule: rulePixField, message: pixFields[k] + " is required"}
		}
	}
	return nil
}

// pixTexts is the text of each field, nil when the field is absent, not given (an optional field that is null) or not
// text, and the index of the first field that breaks rulePixField: a required field that is null or not text, or an
// optional field that is not text. It is -1 when none does.
func pixTexts(values []json.RawMessage) (text []*string, first int) {
	text = make([]*string, len(values))
	first = -1
	for k, v := range values {
		t, bad := pixText(k, v)
		if bad && first < 0 {
			first = k
		}
		text[k] = t
	}
	return text, first
}

// pixText is the text of field k, nil when the field is absent, not given or not text, and whether the field breaks
// rulePixField.
func pixText(k int, v json.RawMessage) (*string, bool) {
	if len(v) == 0 || (string(v) == "null" && k >= 3) {
		return nil, false
	}
	var s string
	if string(v) == "null" || json.Unmarshal(v, &s) != nil {
		return nil, true
	}
	return &s, false
}

// libraryFirst is the library's error for in when it names a field before first, else nil.
func libraryFirst(in pixcode.Input, first int) error {
	_, err := pixcode.Build(in)
	var lib *brasilinterface.Error
	if errors.As(err, &lib) && slices.Index(pixFields, lib.Field) < first {
		return lib
	}
	return nil
}

// orEmpty is the text of s, or "" when s is absent.
func orEmpty(s *string) string {
	if s == nil {
		return ""
	}
	return *s
}
