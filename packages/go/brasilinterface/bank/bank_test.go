package bank_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/bank"
)

func TestGetByCodeFindsAParticipantAndItsNullCode(t *testing.T) {
	t.Parallel()
	got, ok := bank.GetByCode(" 001 ")
	if !ok || got.Ispb != "00000000" || got.ShortName != "BCO DO BRASIL S.A." {
		t.Fatalf("GetByCode(001) = %+v, %v", got, ok)
	}
	if got.Code == nil || *got.Code != "001" || !got.ParticipatesInCompe {
		t.Fatalf("GetByCode(001) code or compe = %+v", got)
	}
	bacen, ok := bank.GetByIspb("00038166")
	if !ok || bacen.Code != nil || bacen.ParticipatesInCompe {
		t.Fatalf("GetByIspb(00038166) = %+v, %v: want no code and no compe", bacen, ok)
	}
}

func TestLookupsGiveFalseForAbsentOrMalformedKeys(t *testing.T) {
	t.Parallel()
	for _, code := range []string{"000", "0", "01", "n/a", "", "１２３", "0000", "999"} {
		if _, ok := bank.GetByCode(code); ok {
			t.Errorf("GetByCode(%q) found a participant", code)
		}
	}
	for _, ispb := range []string{"0000000", "000000000", "0000000a", "001", "", "99999999"} {
		if _, ok := bank.GetByIspb(ispb); ok {
			t.Errorf("GetByIspb(%q) found a participant", ispb)
		}
	}
}

func TestListHasAllParticipantsInISPBOrder(t *testing.T) {
	t.Parallel()
	all := bank.List()
	if len(all) != 474 {
		t.Fatalf("List has %d rows, want 474", len(all))
	}
	for i := 1; i < len(all); i++ {
		if all[i-1].Ispb >= all[i].Ispb {
			t.Fatalf("row %d is not after row %d", i, i-1)
		}
	}
}
