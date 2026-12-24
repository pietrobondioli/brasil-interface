package eval_test

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"regexp"
	"slices"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/eval"
)

const (
	argsKey         = "args"
	optionsKey      = "options"
	modeKey         = "mode"
	formattedKey    = "formatted"
	invalidArgument = "invalid_argument"
	cpfParse        = "cpf.parse"
	pixBuild        = "pixCode.build"
	pixR34          = "pixCode.R34"
	brasilia        = "BRASILIA"
	cityKey         = "merchantCity"
	nameKey         = "merchantName"
	pixKeyField     = "pixKey"
	isBusinessDay   = "date.isBusinessDay"
	ruleUF          = "C-NORM-9"
	notText         = "not representable: argument 0 is not a string in Go"
)

// specCase is one case of spec/cases.
type specCase struct {
	ID      string         `json:"id"`
	Fn      string         `json:"fn"`
	Args    []any          `json:"args"`
	Options map[string]any `json:"options"`
	Tags    []string       `json:"tags"`
	Expect  expectation    `json:"expect"`
}

type expectation struct {
	Returns  any      `json:"returns"`
	Error    *errKind `json:"error"`
	Matches  *string  `json:"matches"`
	Property any      `json:"property"`
}

type errKind struct {
	Kind string `json:"kind"`
}

// loadCases returns every spec case the Go runner checks: the property cases and the tags conformance.json
// marks n/a for Go are left out, as tools/conformance/run.py leaves them out.
func loadCases(t *testing.T) []*specCase {
	t.Helper()
	na := naTags(t)
	cases := os.DirFS(specDir(t))
	files, err := fs.Glob(cases, "*.json")
	must(t, err)
	out := make([]*specCase, 0, len(files))
	for _, f := range files {
		out = append(out, runnable(t, cases, f, na)...)
	}
	if len(out) == 0 {
		t.Fatal("no spec cases loaded")
	}
	return out
}

// runnable is the cases of one spec file that the Go runner checks.
func runnable(t *testing.T, fsys fs.FS, name string, na map[string]bool) []*specCase {
	t.Helper()
	var doc struct {
		Package string      `json:"package"`
		Cases   []*specCase `json:"cases"`
	}
	readJSON(t, fsys, name, &doc)
	if doc.Package == "apis" {
		return nil // the apis module runs these, not this one (C-NET-4)
	}
	var out []*specCase
	for _, c := range doc.Cases {
		if c.Expect.Property == nil && !hasAny(c.Tags, na) {
			out = append(out, c)
		}
	}
	return out
}

// naTags is the set of tags conformance.json marks n/a for Go.
func naTags(t *testing.T) map[string]bool {
	t.Helper()
	var conf struct {
		NATags []string `json:"na_tags"`
	}
	readJSON(t, os.DirFS("../.."), "conformance.json", &conf)
	na := make(map[string]bool, len(conf.NATags))
	for _, tag := range conf.NATags {
		na[tag] = true
	}
	return na
}

// specDir is spec/cases in the nearest ancestor of the working directory that has it.
func specDir(t *testing.T) string {
	t.Helper()
	dir, err := os.Getwd()
	must(t, err)
	for {
		cases := filepath.Join(dir, "spec", "cases")
		if info, err := os.Stat(cases); err == nil && info.IsDir() {
			return cases
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			t.Fatal("spec/cases not found above the working directory")
		}
		dir = parent
	}
}

func readJSON(t *testing.T, fsys fs.FS, name string, v any) {
	t.Helper()
	b, err := fs.ReadFile(fsys, name)
	must(t, err)
	if err := json.Unmarshal(b, v); err != nil {
		t.Fatalf("%s: %v", name, err)
	}
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func hasAny(tags []string, set map[string]bool) bool {
	for _, tag := range tags {
		if set[tag] {
			return true
		}
	}
	return false
}

// serve sends one request through eval.Serve and returns the one response line.
func serve(t *testing.T, req map[string]any) map[string]any {
	t.Helper()
	line, err := json.Marshal(req)
	must(t, err)
	var out bytes.Buffer
	must(t, eval.Serve(bytes.NewReader(append(line, '\n')), &out))
	var resp map[string]any
	if err := json.Unmarshal(out.Bytes(), &resp); err != nil {
		t.Fatalf("response %q: %v", out.String(), err)
	}
	return resp
}

// crashed reports whether resp is a crash, the shape a non-library failure takes.
// errorOf is the error object of a response, or nil when it has none.
func errorOf(resp map[string]any) map[string]any {
	if e, ok := resp["error"].(map[string]any); ok {
		return e
	}
	return nil
}

func crashed(resp map[string]any) bool {
	_, ok := resp["crash"]
	return ok && len(resp) == 1
}

// TestConformance compares every spec case the way tools/conformance/run.py does.
func TestConformance(t *testing.T) {
	t.Parallel()
	for _, c := range loadCases(t) {
		opts := c.Options
		if opts == nil {
			opts = map[string]any{}
		}
		t.Run(c.ID, func(t *testing.T) {
			t.Parallel()
			got := serve(t, map[string]any{"fn": c.Fn, argsKey: c.Args, optionsKey: opts})
			if reason := mismatch(got, c); reason != "" {
				t.Fatalf("%s: %s (got %v)", c.ID, reason, got)
			}
		})
	}
}

// mismatch is the run.py check for one case: "" when the response is what the case expects. An error matches
// on its kind and function and has the five C-ERR-3 fields; a matches pattern must match the whole returned
// string, and anything else must equal returns.
func mismatch(got map[string]any, c *specCase) string {
	if c.Expect.Error != nil {
		e, ok := got["error"].(map[string]any)
		if !ok || e["kind"] != c.Expect.Error.Kind || e["function"] != c.Fn {
			return "want error " + c.Expect.Error.Kind
		}
		return errorShape(e)
	}
	if c.Expect.Matches != nil {
		return matchReason(got, *c.Expect.Matches)
	}
	if !reflect.DeepEqual(got, map[string]any{"returns": c.Expect.Returns}) {
		return "returns differs"
	}
	return ""
}

// errorShape is the C-ERR-3 check of an error object: a message, a rule and a field keys, the rule set, and a field
// for every invalid_argument.
func errorShape(e map[string]any) string {
	msg, isMsg := e["message"].(string)
	field, isField := e["field"].(string)
	rule, isRule := e["rule"].(string)
	_, hasField := e["field"]
	switch {
	case !isMsg || msg == "":
		return "error has no message"
	case !isRule || rule == "":
		return "rule is not set"
	case !hasField:
		return "error has no field key"
	case e["kind"] == invalidArgument && (!isField || field == ""):
		return "invalid_argument has no field"
	}
	return ""
}

func matchReason(got map[string]any, pattern string) string {
	s, ok := got["returns"].(string)
	if !ok || !regexp.MustCompile("^(?:"+pattern+")$").MatchString(s) {
		return "returns does not match /" + pattern + "/"
	}
	return ""
}

// TestMissingArgumentIsACrash sends every spec case that has arguments with none of them, then with all but the
// last, and so on. Go reports a missing argument as a crash, never as a library error.
func TestMissingArgumentIsACrash(t *testing.T) {
	t.Parallel()
	for _, c := range loadCases(t) {
		for n := range c.Args {
			t.Run(fmt.Sprintf("%s/%d", c.ID, n), func(t *testing.T) {
				t.Parallel()
				got := serve(t, map[string]any{"fn": c.Fn, argsKey: c.Args[:n]})
				requireCrashUnlessNull(t, got, c.Args[:n])
			})
		}
	}
}

// requireCrashUnlessNull wants a crash, except when an argument is null: that one is refused before the next is read.
func requireCrashUnlessNull(t *testing.T, got map[string]any, args []any) {
	t.Helper()
	if !crashed(got) && !slices.Contains(args, nil) {
		t.Fatalf("%v gave %v, want a crash", args, got)
	}
}

// TestARequestGoCannotSendIsRefused sends a text argument that is not text, and more arguments than the function
// takes. The adapter answers with its own refusal (DEC-336).
func TestARequestGoCannotSendIsRefused(t *testing.T) {
	t.Parallel()
	for _, c := range []struct {
		fn   string
		args []any
		want string
	}{
		{"cpf.isValid", []any{17286809725}, notText},
		{"date.addBusinessDays", []any{nil, 1}, notText},
		{"date.differenceInBusinessDays", []any{1, 2}, notText},
		{"cpf.isValid", []any{"17286809725", "x"}, "cpf.isValid takes 1 arguments, got 2"},
	} {
		got := serve(t, map[string]any{"fn": c.fn, argsKey: c.args})
		if got["refused"] != c.want || len(got) != 1 {
			t.Errorf("%s %v gave %v, want refused %q", c.fn, c.args, got, c.want)
		}
	}
}

// TestAnotherErrorComesBeforeARefusal sends a text argument that is not text next to a wrong option or a wrong
// argument. The error of that one is the answer (C-SIG-12).
func TestAnotherErrorComesBeforeARefusal(t *testing.T) {
	t.Parallel()
	for _, c := range []struct {
		req  map[string]any
		rule string
	}{
		{map[string]any{"fn": isBusinessDay, argsKey: []any{5}, optionsKey: map[string]any{"uf": "XX"}}, ruleUF},
		{map[string]any{"fn": isBusinessDay, argsKey: []any{5}, optionsKey: map[string]any{"uf": 5}}, ruleUF},
		{map[string]any{"fn": "date.addBusinessDays", argsKey: []any{5, 1.5}}, "date.R18"},
		{map[string]any{"fn": "ie.isValid", argsKey: []any{5, 5}}, ruleUF},
	} {
		e, ok := serve(t, c.req)["error"].(map[string]any)
		if !ok || e["rule"] != c.rule {
			t.Errorf("%v gave %v, want %s", c.req, e, c.rule)
		}
	}
}

// optionCases are the spec cases with options. A case tagged unknown-option is left out: its key is refused
// before any value is read.
func optionCases(t *testing.T) []*specCase {
	t.Helper()
	var out []*specCase
	for _, c := range loadCases(t) {
		if len(c.Options) > 0 && !slices.Contains(c.Tags, "unknown-option") {
			out = append(out, c)
		}
	}
	return out
}

// TestOptionOfTheWrongTypeIsRefused gives every option of every spec case a number, which is neither a bool nor a
// string, and expects invalid_argument naming the option.
func TestOptionOfTheWrongTypeIsRefused(t *testing.T) {
	t.Parallel()
	for _, c := range optionCases(t) {
		bad := numbers(c.Options)
		t.Run(c.ID, func(t *testing.T) {
			t.Parallel()
			got := serve(t, map[string]any{"fn": c.Fn, argsKey: c.Args, optionsKey: bad})
			e, ok := got["error"].(map[string]any)
			if !ok || e["kind"] != invalidArgument || !hasKey(bad, e["field"]) {
				t.Fatalf("options %v gave %v, want invalid_argument naming the option", bad, got)
			}
		})
	}
}

func hasKey(m map[string]any, key any) bool {
	s, ok := key.(string)
	_, in := m[s]
	return ok && in
}

// TestEnumOptionIsReadExactly sends an enum value in another case, which no typed constant has.
func TestEnumOptionIsReadExactly(t *testing.T) {
	t.Parallel()
	got := serve(t, map[string]any{
		"fn": "voterId.isValid", argsKey: []any{"102345670388"}, optionsKey: map[string]any{modeKey: "STRICT"},
	})
	e := errorOf(got)
	if e["kind"] != invalidArgument || e["rule"] != "C-OPT-2" || e["field"] != modeKey {
		t.Fatalf("gave %v, want invalid_argument C-OPT-2 on %s", got, modeKey)
	}
}

// numbers is opts with every value replaced by 1.
func numbers(opts map[string]any) map[string]any {
	out := make(map[string]any, len(opts))
	for k := range opts {
		out[k] = 1
	}
	return out
}

func TestServeSkipsBlankLinesAndCrashesOnBadInput(t *testing.T) {
	t.Parallel()
	in := "\n" + "not json\n" + `{"fn":"nope.fn"}` + "\n\n" + `{"fn":"cpf.isValid","args":["17286809725"]}` + "\n"
	var out bytes.Buffer
	must(t, eval.Serve(strings.NewReader(in), &out))
	lines := strings.Split(strings.TrimSpace(out.String()), "\n")
	if len(lines) != 3 {
		t.Fatalf("got %d response lines, want 3: %q", len(lines), out.String())
	}
	if !strings.Contains(lines[0], `"crash"`) || !strings.Contains(lines[1], "unknown function: nope.fn") {
		t.Fatalf("bad input responses: %q", lines[:2])
	}
	if lines[2] != `{"returns":true}` {
		t.Fatalf("valid request response = %q", lines[2])
	}
}

func TestServeReturnsAReadError(t *testing.T) {
	t.Parallel()
	// A line over the 16 MiB scanner limit stops the reader with an error.
	long := strings.Repeat("x", 16*1024*1024+1)
	if err := eval.Serve(strings.NewReader(long), &bytes.Buffer{}); err == nil {
		t.Fatal("Serve on an oversized line = nil error, want one")
	}
}

type failingWriter struct{}

func (failingWriter) Write([]byte) (int, error) {
	return 0, errors.New("disk full")
}

func TestServeReturnsAWriteError(t *testing.T) {
	t.Parallel()
	in := strings.NewReader(`{"fn":"cpf.isValid","args":["x"]}` + "\n")
	if err := eval.Serve(in, failingWriter{}); err == nil {
		t.Fatal("Serve with a failing writer = nil error, want one")
	}
}

func TestRespondReportsAPanicAsACrash(t *testing.T) {
	t.Parallel()
	reg := map[string]eval.Entry{
		"x.panic": func([]any, map[string]any) (any, error) { panic("boom") },
	}
	got := eval.RespondWith([]byte(`{"fn":"x.panic"}`), reg)
	if got["crash"] != "panic: boom" || len(got) != 1 {
		t.Fatalf("RespondWith = %v, want a crash naming the panic", got)
	}
}

// TestAnArgumentThatIsNotAWholeNumberIsRefusedByItsRule sends a fraction and a text where a whole number is expected
// (DEC-336).
func TestAnArgumentThatIsNotAWholeNumberIsRefusedByItsRule(t *testing.T) {
	t.Parallel()
	for _, year := range []any{2026.5, "2026", nil} {
		e, ok := serve(t, map[string]any{"fn": "date.getHolidays", argsKey: []any{year}})["error"].(map[string]any)
		if !ok || e["kind"] != invalidArgument || e["rule"] != "date.R16" {
			t.Errorf("year %v gave %v, want date.R16", year, e)
		}
	}
}

// TestUndeclaredKeysAreRefused sends options that are not an object, a key that the function does not declare,
// and a record with a key it does not declare. Each is invalid_argument naming the field (C-OPT-1).
func TestUndeclaredKeysAreRefused(t *testing.T) {
	t.Parallel()
	pix := map[string]any{pixKeyField: "123456789", nameKey: "Fulano", cityKey: brasilia, "bogus": "1"}
	wrongCase := map[string]any{"pixkey": "123456789", nameKey: pix[nameKey], cityKey: brasilia}
	cpf := []any{"17286809725"}
	for _, c := range []struct {
		req   map[string]any
		field string
	}{
		{map[string]any{"fn": cpfParse, argsKey: cpf, optionsKey: map[string]any{modeKey: "strict"}}, modeKey},
		{map[string]any{"fn": cpfParse, argsKey: cpf, optionsKey: "strict"}, optionsKey},
		{map[string]any{"fn": cpfParse, argsKey: cpf, optionsKey: []any{1}}, optionsKey},
		{map[string]any{"fn": pixBuild, argsKey: []any{pix}}, "bogus"},
		{map[string]any{"fn": pixBuild, argsKey: []any{wrongCase}}, "pixkey"},
	} {
		got := serve(t, c.req)
		e, ok := got["error"].(map[string]any)
		fn := c.req["fn"]
		if !ok || e["kind"] != invalidArgument || e["function"] != fn || e["field"] != c.field ||
			errorShape(e) != "" {
			t.Errorf("%v gave %v, want invalid_argument on %s", c.req, got, c.field)
		}
	}
}

// TestRgGenerateRefusesANonBoolFormatted covers the adapter's formatted check on its own: the case that
// reaches it is bad-option-value, which Go marks n/a, so the conformance run never gets here.
func TestRgGenerateRefusesANonBoolFormatted(t *testing.T) {
	t.Parallel()
	req := map[string]any{"fn": "rg.generate", argsKey: []any{}, optionsKey: map[string]any{formattedKey: "yes"}}
	got := serve(t, req)
	e, ok := got["error"].(map[string]any)
	if !ok || e["kind"] != invalidArgument || e["field"] != formattedKey {
		t.Fatalf("formatted \"yes\" gave %v, want invalid_argument naming formatted", got)
	}
}

// TestIeGenerateRefusesANonBoolFormatted covers the formatted-option error of ie.generate: its conformance case
// names an unsupported UF first, so the check that refuses the option runs only here.
func TestIeGenerateRefusesANonBoolFormatted(t *testing.T) {
	t.Parallel()
	opts := map[string]any{"uf": "SP", formattedKey: "yes"}
	req := map[string]any{"fn": "ie.generate", argsKey: []any{}, optionsKey: opts}
	got := serve(t, req)
	e, ok := got["error"].(map[string]any)
	if !ok || e["kind"] != invalidArgument || e["field"] != formattedKey {
		t.Fatalf("formatted \"yes\" gave %v, want invalid_argument naming formatted", got)
	}
}

// TestPassportGenerateReturnsAValue covers the passport.generate entry: its only conformance case is a property the
// runner does not call, so the entry runs only here.
func TestPassportGenerateReturnsAValue(t *testing.T) {
	t.Parallel()
	got := serve(t, map[string]any{"fn": "passport.generate", argsKey: []any{}})
	if v, ok := got["returns"].(string); !ok || len(v) != 8 {
		t.Fatalf("passport.generate gave %v, want an 8-character string", got)
	}
}

// TestSuframaGenerateReturnsAValue covers the suframa.generate entry: its only conformance case is a property the
// runner does not call, so the entry runs only here.
func TestSuframaGenerateReturnsAValue(t *testing.T) {
	t.Parallel()
	got := serve(t, map[string]any{"fn": "suframa.generate", argsKey: []any{}})
	if v, ok := got["returns"].(string); !ok || len(v) != 9 || v[:2] == "00" {
		t.Fatalf("suframa.generate gave %v, want a 9-digit string with no 00 prefix", got)
	}
}
