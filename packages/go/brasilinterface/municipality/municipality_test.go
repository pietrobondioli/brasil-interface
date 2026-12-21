package municipality_test

import (
	"strings"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/municipality"
)

func TestGetByCodeIsNoneForAKeyOverTheCap(t *testing.T) {
	t.Parallel()
	if _, ok := municipality.GetByCode(strings.Repeat("1", 257)); ok {
		t.Fatal("GetByCode of a 257-character key found a row")
	}
}
