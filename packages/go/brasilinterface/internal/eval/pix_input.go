package eval

import (
	"encoding/json"
	"errors"
	"maps"
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/pixcode"
)

// pixFields are the fields of pixCode.build in the spec's order. The first three are required.
var pixFields = []string{"pixKey", "merchantName", "merchantCity", "amount", "txid", "description"}

// rulePixField is the rule of a required field that is missing, a field that is null when it is required, and a
// field that is not text (pixCode.R34).
const rulePixField = "pixCode.R34"

// argPixInput is argument i, the record of pixCode.build. The checks run in the spec's order: a key the record does
// not declare is C-OPT-1, then the first field that is missing or null (when required) or not text is R34. A library
// rule on an earlier field still wins over that R34, so the answer is the first failing field.
func argPixInput(a []any, i int) (pixcode.Input, error) {
	if i >= len(a) {
		return pixcode.Input{}, errors.New("missing argument")
	}
	rec, ok := a[i].(map[string]any)
	if !ok {
		return pixcode.Input{}, invalidArgError{field: "fields", rule: rulePixField, message: "fields is not an object"}
	}
	values, err := pixRecord(rec)
	if err != nil {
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

// pixRecord is the raw JSON of each field of pixCode.build in pixFields order, empty when the field is absent. A key
// the record does not declare is C-OPT-1, the first one in sorted order. The keys are matched exactly: decoding into
// a struct would also match "pixkey" to pixKey, since encoding/json ignores case.
func pixRecord(rec map[string]any) ([]json.RawMessage, error) {
	for _, key := range slices.Sorted(maps.Keys(rec)) {
		if !slices.Contains(pixFields, key) {
			return nil, invalidArgError{field: key, rule: ruleUnknownOption, message: "unknown field"}
		}
	}
	values := make([]json.RawMessage, len(pixFields))
	for k, name := range pixFields {
		if v, ok := rec[name]; ok {
			values[k], _ = json.Marshal(v) // v came from JSON, so it always marshals
		}
	}
	return values, nil
}

// pixTexts is the text of each field, nil when the field is absent, not given (an optional field that is null) or not
// text, and the index of the first field that breaks rulePixField: a required field that is absent, null or not text,
// or an optional field that is not text. It is -1 when none does.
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
// rulePixField: a required field that is absent, null or not text, or an optional field that is not text.
func pixText(k int, v json.RawMessage) (*string, bool) {
	if len(v) == 0 {
		return nil, k < 3
	}
	if string(v) == "null" && k >= 3 {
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
