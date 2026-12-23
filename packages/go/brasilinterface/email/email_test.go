package email_test

import (
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/email"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	valid := []string{
		"user@example.com",
		"USER@EXAMPLE.COM",
		" user@example.com ",
		".a@example.com",
		"a..b@example.com",
		"user@localhost",
		"user@192.168.0.1",
		"o'neil+tag@xn--bcher-kva.example",
		"a@" + strings.Repeat("a", 63) + ".com",
		"a@b.co" + strings.Repeat(" ", 250), // 256 code points: the cap is inclusive
	}
	for _, v := range valid {
		if !email.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	invalid := []string{
		"",
		"   ",
		"user@",
		"@example.com",
		"a@b@c.com",
		"us er@example.com",
		"usér@example.com",
		"user@-a.com",
		"user@a-.com",
		"user@a_b.com",
		"\"a\"@example.com",
		"user@[127.0.0.1]",
		"a@" + strings.Repeat("a", 64) + ".com",
		"a@b.co" + strings.Repeat(" ", 251), // 257 code points: the cap counts the raw input before trim
	}
	for _, v := range invalid {
		if email.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}
