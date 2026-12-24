package main

import (
	"io"
	"os"
	"strings"
	"testing"
)

// TestMainAnswersStdinAndExitsOnAReadError replaces stdin, stdout, stderr and exit, so it runs alone in this
// package.
func TestMainAnswersStdinAndExitsOnAReadError(t *testing.T) {
	t.Parallel()
	oldIn, oldOut, oldErr, oldExit := os.Stdin, os.Stdout, os.Stderr, exit
	t.Cleanup(func() { os.Stdin, os.Stdout, os.Stderr, exit = oldIn, oldOut, oldErr, oldExit })

	got, code := runMain(t, `{"fn":"cpf.isValid","args":["17286809725"]}`+"\n")
	if got != `{"returns":true}`+"\n" || code != -1 {
		t.Fatalf("main = %q, exit %d; want the response and no exit", got, code)
	}
	// A line over the 16 MiB scanner limit makes main report the error on stderr and exit 1.
	got, code = runMain(t, strings.Repeat("x", 16*1024*1024+1))
	if code != 1 || !strings.HasPrefix(got, "read request:") {
		t.Fatalf("main on an oversized line: output %q, exit %d; want a read error and exit 1", got, code)
	}
}

// runMain feeds input to main on a temporary stdin and returns what main wrote to stdout and stderr, and the
// exit code it asked for (-1 when main returned without exiting).
func runMain(t *testing.T, input string) (output string, code int) {
	t.Helper()
	in, err := os.CreateTemp(t.TempDir(), "in")
	must(t, err)
	t.Cleanup(func() { _ = in.Close() })
	_, err = in.WriteString(input)
	must(t, err)
	_, err = in.Seek(0, io.SeekStart)
	must(t, err)
	out, err := os.CreateTemp(t.TempDir(), "out")
	must(t, err)
	t.Cleanup(func() { _ = out.Close() })
	os.Stdin, os.Stdout, os.Stderr = in, out, out
	code = -1
	exit = func(c int) { code = c }
	main()
	_, err = out.Seek(0, io.SeekStart)
	must(t, err)
	b, err := io.ReadAll(out)
	must(t, err)
	return string(b), code
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}
