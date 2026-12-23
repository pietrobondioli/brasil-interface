package ie

import "io"

// GenerateFrom is Generate with a scripted random source, so a test can fix the draws.
func GenerateFrom(r io.Reader, opts ...GenerateOption) (string, error) {
	return generateWith(r, opts...)
}
