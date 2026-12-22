package phone

import "io"

// GenerateFrom is Generate with a scripted random source, so a test can force a redraw.
func GenerateFrom(r io.Reader, opts ...GenerateOption) string {
	return generateWith(r, opts...)
}
