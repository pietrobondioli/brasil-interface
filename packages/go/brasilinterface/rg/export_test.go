package rg

import "io"

// GenerateFrom is Generate with a scripted random source, so a test can force the draws.
func GenerateFrom(r io.Reader, opts ...GenerateOption) (string, error) {
	return generateWith(r, opts...)
}
