// Command eval is the conformance eval program (tools/conformance/PROTOCOL.md): one JSON request per
// stdin line, one JSON response per stdout line. Only *brasilinterface.Error becomes "error"; a panic
// or any other error becomes "crash".
package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"fmt"
	"os"

	brasilinterface "github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
)

// entry calls one public function with JSON arguments and options and returns its Go result.
type entry func(a []any, o map[string]any) (any, error)

type request struct {
	Fn      string         `json:"fn"`
	Args    []any          `json:"args"`
	Options map[string]any `json:"options"`
}

func main() {
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 0, 64*1024), 16*1024*1024)
	out := json.NewEncoder(os.Stdout)
	for in.Scan() {
		if len(in.Bytes()) == 0 {
			continue
		}
		if err := out.Encode(respond(in.Bytes())); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}
	if err := in.Err(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

// respond runs one request. A panic is reported as a crash (C-ERR-6), never as a library error.
func respond(line []byte) (resp map[string]any) {
	defer func() {
		if r := recover(); r != nil {
			resp = map[string]any{"crash": fmt.Sprint("panic: ", r)}
		}
	}()
	var req request
	if err := json.Unmarshal(line, &req); err != nil {
		return map[string]any{"crash": err.Error()}
	}
	call, ok := registry[req.Fn]
	if !ok {
		return map[string]any{"crash": "unknown function: " + req.Fn}
	}
	v, err := call(req.Args, req.Options)
	var lib *brasilinterface.Error
	switch {
	case errors.As(err, &lib):
		return map[string]any{"error": map[string]any{"kind": string(lib.Kind), "function": lib.Function}}
	case err != nil:
		return map[string]any{"crash": err.Error()}
	}
	return map[string]any{"returns": v}
}
