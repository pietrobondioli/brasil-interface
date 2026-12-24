package eval_test

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/eval"
)

const (
	listStates         = "ibge.listStates"
	listMunicipalities = "ibge.listMunicipalities"
	getInfoByAddress   = "cep.getInfoByAddress"
	bcbSgs             = "bcbSgs.getSeries"
	badOption          = `{"retries":1}`
	day                = "2024-01-01"
	nextDay            = "2024-01-02"
)

// answer runs one request line through Serve and returns the one response, decoded.
func answer(t *testing.T, line string) map[string]any {
	t.Helper()
	var out bytes.Buffer
	if err := eval.Serve(strings.NewReader(line+"\n"), &out); err != nil {
		t.Fatal(err)
	}
	var resp map[string]any
	if err := json.Unmarshal(out.Bytes(), &resp); err != nil {
		t.Fatalf("response %q: %v", out.String(), err)
	}
	return resp
}

// request is a request line for fn, with the given args and options, as JSON.
func request(t *testing.T, fn string, args []any, options string) string {
	t.Helper()
	m := map[string]any{"fn": fn, "args": args}
	if options != "" {
		m["options"] = json.RawMessage(options)
	}
	line, err := json.Marshal(m)
	if err != nil {
		t.Fatal(err)
	}
	return string(line)
}

// apiError is the error response of kind invalid_argument for fn, with its field, rule and message.
func apiError(fn, field, rule, message string) map[string]any {
	return map[string]any{"error": map[string]any{
		"kind": "invalid_argument", "function": fn, "message": message, "rule": rule, "field": field,
	}}
}

func crash(msg string) map[string]any {
	return map[string]any{"crash": msg}
}

func TestUnknownAndBadLines(t *testing.T) {
	t.Parallel()
	if got := answer(t, `{"fn":"nope","args":[]}`); fmt.Sprint(got) != fmt.Sprint(crash("unknown function: nope")) {
		t.Errorf("unknown function = %v", got)
	}
	if got := answer(t, `not json`); got["crash"] == nil {
		t.Errorf("not JSON = %v; want a crash", got)
	}
}

// coverEveryFunction fails for each function the registry serves that the given cases leave out, so a new function
// cannot slip past the tests that walk the list.
func coverEveryFunction(t *testing.T, cases map[string][]any) {
	t.Helper()
	for _, fn := range eval.Functions() {
		if _, ok := cases[fn]; !ok {
			t.Errorf("%s has no case here", fn)
		}
	}
}

// TestEveryFunctionRefusesABadOption covers the options of each function, not only of listStates.
func TestEveryFunctionRefusesABadOption(t *testing.T) {
	t.Parallel()
	cases := map[string][]any{
		bcbSgs:                             {433, day, day},
		"bcbSgs.selic":                     {day, day},
		"bcbSgs.ipca":                      {day, day},
		"bcbSgs.cdi":                       {day, day},
		"bcbPtax.getRate":                  {"USD", day},
		"bcbFocus.getExpectations":         {"IPCA"},
		listStates:                         nil,
		"ibge.listRegions":                 nil,
		listMunicipalities:                 {"SP"},
		"ibge.getMunicipality":             {"3550308"},
		"ibge.getCnae":                     {"6201501"},
		"brasilApi.banks":                  nil,
		"brasilApi.cnpj":                   {"50926201000192"},
		"brasilApi.ddd":                    {"11"},
		"brasilApi.holidays":               {2026},
		"brasilApi.fipe":                   nil,
		"brasilApi.isbn":                   {"9788535902778"},
		"brasilApi.ncm":                    {"84713012"},
		"brasilApi.pixParticipants":        nil,
		"brasilApi.registroBrAvailability": {"exemplo.com.br"},
		"brasilApi.rates":                  nil,
		"brasilApi.cptec":                  {244},
		"cep.getAddressInfo":               {"01001000"},
		getInfoByAddress:                   {"SP", "São Paulo", "Paulista"},
	}
	coverEveryFunction(t, cases)
	for fn, args := range cases {
		got := answer(t, request(t, fn, args, `{"baseUrl":1}`))
		if fmt.Sprint(got) != fmt.Sprint(apiError(fn, "baseUrl", "C-OPT-2", "option is not a string")) {
			t.Errorf("%s: %v", fn, got)
		}
	}
}

// TestRequestsAnswer covers the protocol's answers for bad arguments and options. None of these reaches the network.
func TestRequestsAnswer(t *testing.T) {
	t.Parallel()
	cases := map[string]struct {
		line string
		want map[string]any
	}{
		"zero timeout": {
			request(t, listStates, nil, `{"timeout":0}`),
			apiError(listStates, "timeout", "C-NET-2", "timeout must be above 0"),
		},
		"unknown option": {
			request(t, listStates, nil, badOption),
			apiError(listStates, "retries", "C-OPT-1", "unknown option"),
		},
		"options not an object": {
			request(t, listStates, nil, `[1]`),
			apiError(listStates, "options", "C-OPT-1", "options is not a JSON object"),
		},
		"relative baseUrl": {
			request(t, listStates, nil, `{"baseUrl":"/x"}`),
			apiError(listStates, "baseUrl", "C-NET-2", "baseUrl must be an absolute http or https URL"),
		},
		"bad code": {
			request(t, "ibge.getMunicipality", []any{"123"}, ""),
			apiError("ibge.getMunicipality", "code", "ibge.R2", "code is not 7 digits"),
		},
		"bad UF": {
			request(t, listMunicipalities, []any{"XX"}, ""),
			apiError(listMunicipalities, "uf", "C-NORM-9", "uf is not one of the 27 codes"),
		},
		"UF is a number": {
			request(t, listMunicipalities, []any{1}, ""),
			apiError(listMunicipalities, "uf", "C-NORM-9", "uf is not a string"),
		},
		"fraction code": {
			request(t, bcbSgs, []any{1.5, day, nextDay}, ""),
			apiError(bcbSgs, "code", "bcbSgs.R1", "code must be 1 to 2^53 - 1"),
		},
		"code past 2^53": {
			request(t, bcbSgs, []any{9007199254740994.0, "a", "b"}, ""),
			apiError(bcbSgs, "code", "bcbSgs.R1", "code must be 1 to 2^53 - 1"),
		},
		"code below the int range": {
			request(t, bcbSgs, []any{-1e20, "a", "b"}, ""),
			apiError(bcbSgs, "code", "bcbSgs.R1", "code must be 1 to 2^53 - 1"),
		},
	}
	for name, c := range cases {
		if got := answer(t, c.line); fmt.Sprint(got) != fmt.Sprint(c.want) {
			t.Errorf("%s: %v; want %v", name, got, c.want)
		}
	}
}

// TestARequestGoCannotSendIsRefused sends a date that is not text and one argument too many (DEC-336). The error of
// another argument comes first (C-SIG-12).
func TestARequestGoCannotSendIsRefused(t *testing.T) {
	t.Parallel()
	cases := map[string]struct {
		line string
		want map[string]any
	}{
		"date is a number": {
			request(t, bcbSgs, []any{433, 5, nextDay}, ""),
			map[string]any{"refused": "not representable: argument 1 is not a string in Go"},
		},
		"date is a number and the code is wrong": {
			request(t, bcbSgs, []any{0, 5, nextDay}, ""),
			apiError(bcbSgs, "code", "bcbSgs.R1", "code must be 1 to 2^53 - 1"),
		},
		"one argument too many": {
			request(t, listMunicipalities, []any{"SP", "x"}, ""),
			map[string]any{"refused": listMunicipalities + " takes 1 arguments, got 2"},
		},
	}
	for name, c := range cases {
		if got := answer(t, c.line); fmt.Sprint(got) != fmt.Sprint(c.want) {
			t.Errorf("%s: %v; want %v", name, got, c.want)
		}
	}
}

// TestNullOptionsAreNotGiven checks that null options, and a null option, are the same as not giving them (DEC-334).
// Options are read first, so the error of the bad UF shows they were taken. None reaches the network.
func TestNullOptionsAreNotGiven(t *testing.T) {
	t.Parallel()
	want := fmt.Sprint(apiError(listMunicipalities, "uf", "C-NORM-9", "uf is not one of the 27 codes"))
	for _, options := range []string{`null`, `{"baseUrl":null}`} {
		if got := answer(t, request(t, listMunicipalities, []any{"XX"}, options)); fmt.Sprint(got) != want {
			t.Errorf("options %s: %v; want %s", options, got, want)
		}
	}
}

// TestBadOptionValuesAnswer covers the protocol's answers for options of the wrong type or range.
// None reaches the network.
func TestBadOptionValuesAnswer(t *testing.T) {
	t.Parallel()
	cases := map[string]struct {
		line string
		want map[string]any
	}{
		"userAgent not a string": {
			request(t, listStates, nil, `{"userAgent":1}`),
			apiError(listStates, "userAgent", "C-OPT-2", "option is not a string"),
		},
		"timeout not a number": {
			request(t, listStates, nil, `{"timeout":"x"}`),
			apiError(listStates, "timeout", "C-OPT-2", "option is not a number"),
		},
		"negative timeout": {
			request(t, listStates, nil, `{"timeout":-1}`),
			apiError(listStates, "timeout", "C-NET-2", "timeout must be above 0"),
		},
		"provider not a string": {
			request(t, "cep.getAddressInfo", []any{"01001000"}, `{"provider":1}`),
			apiError("cep.getAddressInfo", "provider", "C-OPT-2", "option is not a string"),
		},
		"provider not known": {
			request(t, "cep.getAddressInfo", []any{"01001000"}, `{"provider":"cepAberto"}`),
			apiError("cep.getAddressInfo", "provider", "C-OPT-2", "option is not a provider"),
		},
	}
	for name, c := range cases {
		if got := answer(t, c.line); fmt.Sprint(got) != fmt.Sprint(c.want) {
			t.Errorf("%s: %v; want %v", name, got, c.want)
		}
	}
}

func TestSuccessfulCallsUseTheOptions(t *testing.T) {
	t.Parallel()
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.UserAgent() != "tester" {
			w.WriteHeader(599)
			return
		}
		body := map[string]string{
			"/api/v1/localidades/regioes":       `[{"id":1,"sigla":"N","nome":"Norte"}]`,
			"/api/v2/cnae/subclasses/4929902":   "[]",
			"/dados/serie/bcdata.sgs.433/dados": "[]",
		}[r.URL.Path]
		if body == "" {
			w.WriteHeader(599)
			return
		}
		_, _ = io.WriteString(w, body)
	}))
	t.Cleanup(s.Close)
	options := fmt.Sprintf(`{"baseUrl":%q,"userAgent":"tester","timeout":1e300}`, s.URL)
	got := answer(t, request(t, "ibge.listRegions", nil, options))
	if returns, ok := got["returns"].([]any); !ok || len(returns) != 1 {
		t.Fatalf("listRegions = %v", got)
	}
	if got := answer(t, request(t, "ibge.getCnae", []any{"4929902"}, options)); got["returns"] != nil {
		t.Errorf("getCnae = %v; want null", got)
	}
}

func TestSeriesCallUsesTheOptions(t *testing.T) {
	t.Parallel()
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.UserAgent() != "tester" || r.URL.Path != "/dados/serie/bcdata.sgs.433/dados" {
			w.WriteHeader(599)
			return
		}
		_, _ = io.WriteString(w, "[]")
	}))
	t.Cleanup(s.Close)
	options := fmt.Sprintf(`{"baseUrl":%q,"userAgent":"tester","timeout":1e300}`, s.URL)
	got := answer(t, request(t, bcbSgs, []any{433, day, day}, options))
	if returns, ok := got["returns"].([]any); !ok || len(returns) != 0 {
		t.Errorf("getSeries = %v; want an empty list", got)
	}
}

// ufFirst are the functions whose first argument is a UF: a null UF is C-NORM-9, not a crash.
var ufFirst = map[string]bool{listMunicipalities: true, getInfoByAddress: true}

// checkBrokenArg sets argument i of fn to null, which the library or the adapter refuses, and drops it with the ones
// after it, which is a crash.
func checkBrokenArg(t *testing.T, fn string, args []any, i int) {
	t.Helper()
	broken := append([]any{}, args...)
	broken[i] = nil
	if line := request(t, fn, broken, ""); i == 0 && ufFirst[fn] {
		want := apiError(fn, "uf", "C-NORM-9", "uf is not a string")
		if got := answer(t, line); fmt.Sprint(got) != fmt.Sprint(want) {
			t.Errorf("%s with a null uf: %v; want %v", fn, got, want)
		}
	} else {
		_, isText := args[i].(string)
		if got := answer(t, line); isText != (got["refused"] != nil) || isText != (got["error"] == nil) {
			t.Errorf("%s with argument %d null: %v", fn, i, got)
		}
	}
	checkCrash(t, request(t, fn, args[:i], ""), fn)
}

// TestEveryEntryChecksItsArguments breaks or drops each argument of each entry. The entry answers with a
// refusal or a crash, and makes no request.
func TestEveryEntryChecksItsArguments(t *testing.T) {
	t.Parallel()
	entries := map[string][]any{
		bcbSgs:                             {433, day, nextDay},
		"bcbSgs.selic":                     {day, nextDay},
		"bcbSgs.ipca":                      {day, nextDay},
		"bcbSgs.cdi":                       {day, nextDay},
		"bcbPtax.getRate":                  {"USD", day},
		"bcbFocus.getExpectations":         {"IPCA"},
		listStates:                         {},
		"ibge.listRegions":                 {},
		listMunicipalities:                 {"SP"},
		"ibge.getMunicipality":             {"1302603"},
		"ibge.getCnae":                     {"4929902"},
		"brasilApi.banks":                  {},
		"brasilApi.cnpj":                   {"50926201000192"},
		"brasilApi.ddd":                    {"11"},
		"brasilApi.holidays":               {2026},
		"brasilApi.fipe":                   {},
		"brasilApi.isbn":                   {"9788535902778"},
		"brasilApi.ncm":                    {"84713012"},
		"brasilApi.pixParticipants":        {},
		"brasilApi.registroBrAvailability": {"exemplo.com.br"},
		"brasilApi.rates":                  {},
		"brasilApi.cptec":                  {244},
		"cep.getAddressInfo":               {"01001000"},
		getInfoByAddress:                   {"SP", "São Paulo", "Paulista"},
	}
	coverEveryFunction(t, entries)
	for fn, args := range entries {
		for i := range args {
			checkBrokenArg(t, fn, args, i)
		}
		if got := answer(t, request(t, fn, args, badOption)); got["error"] == nil {
			t.Errorf("%s with an unknown option: %v; want invalid_argument", fn, got)
		}
	}
}

// checkCrash fails unless the request line gets a crash.
func checkCrash(t *testing.T, line, fn string) {
	t.Helper()
	if got := answer(t, line); got["crash"] == nil {
		t.Errorf("%s: %v; want a crash", fn, got)
	}
}

// TestBlankLinesAreSkipped checks that blank lines get no response line.
func TestBlankLinesAreSkipped(t *testing.T) {
	t.Parallel()
	var out bytes.Buffer
	if err := eval.Serve(strings.NewReader("\n\n"), &out); err != nil || out.Len() != 0 {
		t.Errorf("blank lines answered %q, %v", out.String(), err)
	}
}

func TestRateLimitIsGivenRetryAfter(t *testing.T) {
	t.Parallel()
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Retry-After", "30")
		w.WriteHeader(http.StatusTooManyRequests)
	}))
	t.Cleanup(s.Close)
	got := answer(t, request(t, listStates, nil, fmt.Sprintf(`{"baseUrl":%q}`, s.URL)))
	want := map[string]any{
		"kind": "rate_limited", "function": listStates, "message": "HTTP 429", "rule": "C-ERR-2", "field": nil,
		"retryAfter": float64(30),
	}
	if fmt.Sprint(got["error"]) != fmt.Sprint(want) {
		t.Errorf("429 = %v; want %v", got, want)
	}
}

func TestPanicIsACrash(t *testing.T) {
	t.Parallel()
	reg := map[string]eval.Entry{"p": func([]any, map[string]any) (any, error) { panic("boom") }}
	got := eval.RespondWith([]byte(`{"fn":"p"}`), reg)
	if got["crash"] != "panic: boom" {
		t.Errorf("panic = %v", got)
	}
}

func TestServeFailures(t *testing.T) {
	t.Parallel()
	if err := eval.Serve(strings.NewReader(`{"fn":"nope"}`+"\n"), failingWriter{}); err == nil ||
		!strings.HasPrefix(err.Error(), "write response:") {
		t.Errorf("write failure = %v", err)
	}
	long := strings.Repeat("x", 16*1024*1024+1)
	if err := eval.Serve(strings.NewReader(long), io.Discard); err == nil ||
		!strings.HasPrefix(err.Error(), "read request:") {
		t.Errorf("oversized line = %v", err)
	}
}

type failingWriter struct{}

func (failingWriter) Write([]byte) (int, error) {
	return 0, errors.New("closed")
}
