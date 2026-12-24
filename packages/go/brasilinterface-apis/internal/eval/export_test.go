package eval

import (
	"maps"
	"slices"
)

// Functions is the id of every function the registry serves, sorted.
func Functions() []string {
	return slices.Sorted(maps.Keys(registry))
}

// Entry and RespondWith let a test run a registry of its own, such as one entry that panics.
type Entry = entry

// RespondWith is the handler Serve runs for each line, with the registry given.
func RespondWith(line []byte, reg map[string]Entry) map[string]any {
	return respond(line, reg)
}

// ArgInt is the argument reader the adapters use, for the adapter test.
var ArgInt = argInt
