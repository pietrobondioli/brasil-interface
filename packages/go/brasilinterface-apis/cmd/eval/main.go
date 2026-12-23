// Command eval is the conformance eval program (tools/conformance/PROTOCOL.md). The protocol is in
// internal/eval; this file only connects it to stdin and stdout.
package main

import (
	"fmt"
	"os"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/eval"
)

// exit is os.Exit, a variable so a test can see the failure path.
var exit = os.Exit

func main() {
	if err := eval.Serve(os.Stdin, os.Stdout); err != nil {
		_, _ = fmt.Fprintln(os.Stderr, err)
		exit(1)
	}
}
