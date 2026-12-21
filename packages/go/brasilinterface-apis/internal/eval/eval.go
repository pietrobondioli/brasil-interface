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
	"math"

	apis "github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis"
)

// entry calls one public function with JSON arguments and options and returns its Go result.
type entry func(a []any, o map[string]any) (any, error)

type request struct {
	Fn      string         `json:"fn"`
	Args    []any          `json:"args"`
	Options map[string]any `json:"options"`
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
	v, err := call(req.Args, req.Options)
	var lib *apis.Error
	switch {
	case errors.As(err, &lib):
		return map[string]any{"error": errorObject(lib, req.Fn)}
	case err != nil:
		return crash(err.Error())
	}
	return map[string]any{"returns": v}
}

// errorObject is the error of a reply: its kind and function, and retryAfter in whole seconds when the API gave one.
func errorObject(lib *apis.Error, fn string) map[string]any {
	e := map[string]any{"kind": string(lib.Kind), "function": fn}
	if lib.RetryAfter != nil {
		e["retryAfter"] = int64(math.Round(lib.RetryAfter.Seconds()))
	}
	return e
}

func crash(msg string) map[string]any {
	return map[string]any{"crash": msg}
}
