package suframa_test

import (
	"bytes"
	"errors"
	"strings"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/suframa"
)

const (
	ruleLength = "suframa.R1"
	ruleOther  = "suframa.R2"
)

// wantError checks that err is a library error of kind, raised by fn with rule (C-ERR-3). It never compares messages.
func wantError(t *testing.T, err error, kind brasilinterface.Kind, fn, rule string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != kind || e.Function != fn || e.Rule != rule {
		t.Fatalf("error = {%s %s %s}, want {%s %s %s}", e.Kind, e.Function, e.Rule, kind, fn, rule)
	}
}

func TestIsValidChecksTheCheckDigit(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"200123459", "010234560", "600100235", "10234560", " 200123459\n"} {
		if !suframa.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"", "12345678", "200123450", "001234560", "1234567890", "20.012.345-9", "200 123 459",
		"2001234\n59", "200123459" + strings.Repeat(" ", 250),
	} {
		if suframa.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormatAndParsePadAndDoNotCheck(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"12345678", "012345678"},
		{" 200123459\n", "200123459"},
		{"200123450", "200123450"},
		{"001234560", "001234560"},
	} {
		got, err := suframa.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
		got, err = suframa.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v; want %q", c.in, got, err, c.want)
		}
	}
}

func TestFormatAndParseNameTheRuleEachWrongShapeBreaks(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, rule string }{
		{"", ruleLength},
		{"1234567890", ruleLength},
		{"12345678A", ruleLength},
		{"1" + strings.Repeat("2", 299), ruleLength},
		{"20.012.345-9", ruleOther},
		{"200 123 459", ruleOther},
		{"2001234\n59", ruleOther},
	} {
		_, err := suframa.Format(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "suframa.format", c.rule)
		_, err = suframa.Parse(c.in)
		wantError(t, err, brasilinterface.KindInvalidInput, "suframa.parse", c.rule)
	}
}

func TestGenerateIsValidWithNoZeroPrefix(t *testing.T) {
	t.Parallel()
	for range 200 {
		v := suframa.Generate()
		if len(v) != 9 || strings.HasPrefix(v, "00") || !suframa.IsValid(v) {
			t.Fatalf("Generate() = %q, want 9 digits with no 00 prefix that is valid", v)
		}
	}
}

// TestGenerateRedrawsAPrefixOf00 scripts the draws: eight zero digits give 00000000, which starts with 00 and is
// redrawn; eight 1 digits give 11111111, whose check digit is 0.
func TestGenerateRedrawsAPrefixOf00(t *testing.T) {
	t.Parallel()
	script := append(make([]byte, 8), bytes.Repeat([]byte{1}, 8)...)
	if got := suframa.GenerateFrom(bytes.NewReader(script)); got != "111111110" {
		t.Fatalf("GenerateFrom = %q, want 111111110", got)
	}
}
