// Package eval is the conformance eval protocol (tools/conformance/PROTOCOL.md): one JSON request per input
// line, one JSON response per output line. Only *apis.Error becomes "error"; a panic or any other error becomes
// "crash".
package eval

import (
	"bufio"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"maps"
	"math"
	"slices"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

// entry calls one public function with JSON arguments and options and returns its Go result.
type entry func(a []any, o map[string]any) (any, error)

type request struct {
	Fn      string          `json:"fn"`
	Args    []any           `json:"args"`
	Options json.RawMessage `json:"options"`
}

// invalidArgError is a value the JSON boundary refuses: invalid_argument, naming field (C-OPT-1).
type invalidArgError struct {
	field   string
	rule    string
	message string
}

func (e invalidArgError) Error() string {
	return e.message
}

// checkOptions reads the options of a request before the call. A missing value is {}. A value that is not a JSON
// object, or a key that fn does not declare, is refused: nothing is dropped.
func checkOptions(fn string, raw json.RawMessage) (map[string]any, error) {
	if len(raw) == 0 {
		return map[string]any{}, nil
	}
	var o map[string]any
	if err := json.Unmarshal(raw, &o); err != nil || o == nil {
		return nil, invalidArgError{field: "options", rule: "C-OPT-1", message: "options is not a JSON object"}
	}
	for _, key := range slices.Sorted(maps.Keys(o)) {
		if !slices.Contains(optionKeys[fn], key) {
			return nil, invalidArgError{field: key, rule: "C-OPT-1", message: "unknown option"}
		}
	}
	return o, nil
}

// Serve answers each request line of in with one response line on out. Blank lines are skipped. It returns an
// error only when reading or writing fails.
func Serve(in io.Reader, out io.Writer) error {
	sc := bufio.NewScanner(in)
	sc.Buffer(make([]byte, 0, 64*1024), 16*1024*1024)
	enc := json.NewEncoder(out)
	for sc.Scan() {
		if len(sc.Bytes()) == 0 {
			continue
		}
		if err := enc.Encode(respond(sc.Bytes(), registry)); err != nil {
			return fmt.Errorf("write response: %w", err)
		}
	}
	if err := sc.Err(); err != nil {
		return fmt.Errorf("read request: %w", err)
	}
	return nil
}

// respond runs one request. A panic is reported as a crash (C-ERR-6), never as a library error.
func respond(line []byte, reg map[string]entry) (resp map[string]any) {
	defer func() {
		if r := recover(); r != nil {
			resp = crash(fmt.Sprint("panic: ", r))
		}
	}()
	var req request
	if err := json.Unmarshal(line, &req); err != nil {
		return crash(err.Error())
	}
	call, ok := reg[req.Fn]
	if !ok {
		return crash("unknown function: " + req.Fn)
	}
	var v any
	o, err := checkOptions(req.Fn, req.Options)
	if err == nil {
		v, err = call(req.Args, o)
	}
	var refused invalidArgError
	if errors.As(err, &refused) {
		err = client.Refuse(req.Fn, apis.KindInvalidArgument, refused.field, refused.rule, refused.Error())
	}
	var lib *apis.Error
	switch {
	case errors.As(err, &lib):
		return map[string]any{"error": errorObject(lib)}
	case err != nil:
		return crash(err.Error())
	}
	return map[string]any{"returns": v}
}

// errorObject is the error of a reply: the five C-ERR-3 fields, and retryAfter in whole seconds when the API gave one.
func errorObject(lib *apis.Error) map[string]any {
	e := map[string]any{
		"kind": string(lib.Kind), "function": lib.Function, "message": lib.Message,
		"rule": orNull(lib.Rule), "field": orNull(lib.Field),
	}
	if lib.RetryAfter != nil {
		e["retryAfter"] = int64(math.Round(lib.RetryAfter.Seconds()))
	}
	return e
}

// orNull is s, or nil (JSON null) when s is "", the Go value of an absent rule or field.
func orNull(s string) any {
	if s == "" {
		return nil
	}
	return s
}

func crash(msg string) map[string]any {
	return map[string]any{"crash": msg}
}
