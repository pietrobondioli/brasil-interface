package eval_test

import (
	"maps"
	"testing"
)

// TestPixRecordNamesTheFirstField checks the record of pixCode.build: a record that is not an object, a missing
// required field, and a field that is null or not text break R34 on the first such field. A library rule on an
// earlier field wins over it.
func TestPixRecordNamesTheFirstField(t *testing.T) {
	t.Parallel()
	base := map[string]any{pixKeyField: "123456789", nameKey: "Fulano", cityKey: brasilia}
	with := func(k string, v any) map[string]any {
		r := map[string]any{}
		maps.Copy(r, base)
		r[k] = v
		return r
	}
	without := func(k string) map[string]any {
		r := map[string]any{}
		maps.Copy(r, base)
		delete(r, k)
		return r
	}
	for _, c := range []struct {
		name, field, rule string
		record            any
	}{
		{"not an object", "fields", pixR34, "x"},
		{"missing key", pixKeyField, pixR34, without(pixKeyField)},
		{"null name", nameKey, pixR34, with(nameKey, nil)},
		{"number key", pixKeyField, pixR34, with(pixKeyField, 1)},
		{"number amount", "amount", pixR34, with("amount", 5)},
		{"library rule on an earlier field wins", pixKeyField, "pixCode.R33", map[string]any{
			pixKeyField: "a b", nameKey: 5, cityKey: brasilia,
		}},
		{"library rule on a later field loses", nameKey, pixR34, with(nameKey, 5)},
		{"bad key before a missing name", pixKeyField, "pixCode.R33", map[string]any{pixKeyField: "a b"}},
		{"a key in the wrong case is undeclared", "pixkey", "C-OPT-1", map[string]any{
			"pixkey": base[pixKeyField], nameKey: base[nameKey], cityKey: base[cityKey],
		}},
	} {
		got := serve(t, map[string]any{"fn": pixBuild, argsKey: []any{c.record}})
		e := errorOf(got)
		if e["kind"] != invalidArgument || e["field"] != c.field || e["rule"] != c.rule {
			t.Errorf("%s: gave %v, want invalid_argument %s on %s", c.name, got, c.rule, c.field)
		}
	}
	for _, r := range []map[string]any{base, with("amount", nil)} {
		if got := serve(t, map[string]any{"fn": pixBuild, argsKey: []any{r}}); got["error"] != nil {
			t.Errorf("%v gave %v, want no error: an optional field not given", r, got)
		}
	}
}

// TestWholeNumbersSaturateAndUFMustBeText sends a whole number past the int range, and a UF that is not text: a
// crash is not an answer, and the UF is C-NORM-9.
func TestWholeNumbersSaturateAndUFMustBeText(t *testing.T) {
	t.Parallel()
	if got := serve(t, map[string]any{"fn": "date.getHolidays", argsKey: []any{-1e20}}); crashed(got) {
		t.Fatalf("a whole number past the int range crashed: %v", got)
	}
	got := serve(t, map[string]any{"fn": "rg.format", argsKey: []any{"17286809725", 5}})
	e := errorOf(got)
	if e["kind"] != invalidArgument || e["field"] != "uf" || e["rule"] != ruleUF {
		t.Fatalf("gave %v, want invalid_argument C-NORM-9 on uf", got)
	}
}
