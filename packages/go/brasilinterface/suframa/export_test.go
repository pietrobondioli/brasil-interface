package suframa

import "io"

// GenerateFrom is Generate with the draws read from r, so a test can script them.
func GenerateFrom(r io.Reader) string {
	return generateWith(r)
}
