package brasilapi_test

import (
	"context"
	"testing"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/brasilapi"
)

func TestIsbn(t *testing.T) {
	t.Parallel()
	body := `{"isbn":"9788535902778","title":"T","subtitle":null,"authors":["A","B"],"publisher":"P","year":2010}`
	got, err := brasilapi.Isbn(context.Background(), "85-359-0277-5", serve(t, one("/api/isbn/v1/8535902775", body)))
	if err != nil || got.Isbn != "9788535902778" || got.Subtitle != nil || len(got.Authors) != 2 ||
		got.Year == nil || *got.Year != 2010 || *got.Publisher != "P" {
		t.Errorf("Isbn = %+v, %v", got, err)
	}
	// An ISBN-10 with a final x is written with X before the request.
	x := "/api/isbn/v1/843759209X"
	if _, err := brasilapi.Isbn(context.Background(), "84375920 9x", serve(t, one(x, body))); err != nil {
		t.Errorf("ISBN-10 with x: %v", err)
	}
	for _, v := range []string{"12345", "978853590277X"} {
		_, err := brasilapi.Isbn(context.Background(), v)
		wantRefusal(t, err, apis.KindInvalidArgument, "isbn", "brasilApi.R11")
	}
	_, err = brasilapi.Isbn(context.Background(), "9780306406157", serve(t, map[string]reply{
		"/api/isbn/v1/9780306406157": {status: 400},
	}))
	wantRefusal(t, err, apis.KindInvalidInput, "isbn", "brasilApi.R11")
	_, err = brasilapi.Isbn(context.Background(), "9788535902778", serve(t, map[string]reply{isbnPath: {status: 404}}))
	wantKind(t, err, apis.KindNotFound)
	noAuthors := `{"isbn":"9788535902778","title":"T","subtitle":null,"authors":null,"publisher":null,"year":null}`
	_, err = brasilapi.Isbn(context.Background(), "9788535902778", serve(t, one(isbnPath, noAuthors)))
	wantKind(t, err, apis.KindUpstream)
	shortIsbn := `{"isbn":"8535902775","title":"T","subtitle":null,"authors":["A"],"publisher":null,"year":null}`
	_, err = brasilapi.Isbn(context.Background(), "9788535902778", serve(t, one(isbnPath, shortIsbn)))
	wantKind(t, err, apis.KindUpstream)
}

func TestNcm(t *testing.T) {
	t.Parallel()
	body := `{"codigo":"8471.30.12","descricao":"De peso <b>inferior</b>",` +
		`"data_inicio":"2022-04-01","data_fim":"9999-12-31"}`
	got, err := brasilapi.Ncm(context.Background(), "8471.30.12", serve(t, one(ncmPath, body)))
	if err != nil || got == nil || got.Code != "84713012" || got.EndDate != "9999-12-31" ||
		got.Description != "De peso <b>inferior</b>" {
		t.Errorf("Ncm = %+v, %v", got, err)
	}
	none, err := brasilapi.Ncm(context.Background(), "85176231", serve(t, map[string]reply{
		"/api/ncm/v1/85176231": {status: 404},
	}))
	if err != nil || none != nil {
		t.Errorf("Ncm for 404 = %v, %v; want nil, nil", none, err)
	}
	_, err = brasilapi.Ncm(context.Background(), "8471.30.1")
	wantRefusal(t, err, apis.KindInvalidArgument, "code", "brasilApi.R13")
	_, err = brasilapi.Ncm(context.Background(), "84713012", serve(t, one(ncmPath, `{"codigo":"84713012"}`)))
	wantKind(t, err, apis.KindUpstream)
	shortCode := `{"codigo":"8471301","descricao":"D","data_inicio":"2022-04-01","data_fim":"9999-12-31"}`
	_, err = brasilapi.Ncm(context.Background(), "84713012", serve(t, one(ncmPath, shortCode)))
	wantKind(t, err, apis.KindUpstream)
}

func TestRegistroBrAvailability(t *testing.T) {
	t.Parallel()
	statuses := map[string]bool{"AVAILABLE": true, "REGISTERED": false, "UNAVAILABLE": false}
	for status, want := range statuses {
		body := `{"fqdn":"exemplo.com.br","status":"` + status + `"}`
		got, err := brasilapi.RegistroBrAvailability(context.Background(), " EXEMPLO.com.br ",
			serve(t, one(regPath, body)))
		if err != nil || got.Domain != "exemplo.com.br" || got.Available != want {
			t.Errorf("%s: %+v, %v; want available %v", status, got, err, want)
		}
	}
	_, err := brasilapi.RegistroBrAvailability(context.Background(), "exemplo.com.br",
		serve(t, one(regPath, `{"fqdn":"exemplo.com.br","status":"PENDING"}`)))
	wantKind(t, err, apis.KindUpstream)
	_, err = brasilapi.RegistroBrAvailability(context.Background(), "exemplo.com.br",
		serve(t, one(regPath, `{"status":"AVAILABLE"}`)))
	wantKind(t, err, apis.KindUpstream)
	for _, v := range []string{"exemplo.com", "-x.com.br", "a..br", "\u212aemplo.com.br"} {
		_, err := brasilapi.RegistroBrAvailability(context.Background(), v)
		wantRefusal(t, err, apis.KindInvalidArgument, "domain", "brasilApi.R16")
	}
}

func TestCptec(t *testing.T) {
	t.Parallel()
	body := `{"cidade":"São Paulo","estado":"SP","atualizado_em":"2026-12-21","clima":[` +
		`{"data":"2026-12-21","condicao":"c","condicao_desc":"Chuva","min":22,"max":null},` +
		`{"data":"2026-12-22","condicao":"d","condicao_desc":"Sol","min":null,"max":29}]}`
	got, err := brasilapi.Cptec(context.Background(), 244, serve(t, one(cptecPath, body)))
	if err != nil || got == nil || got.City != "São Paulo" || len(got.Days) != 2 {
		t.Fatalf("Cptec = %+v, %v", got, err)
	}
	if *got.Days[0].Min != 22 || got.Days[0].Max != nil || got.Days[1].Min != nil || *got.Days[1].Max != 29 {
		t.Errorf("Cptec days = %+v", got.Days)
	}
}

func TestCptecNoneAndRefusal(t *testing.T) {
	t.Parallel()
	none, err := brasilapi.Cptec(context.Background(), 99999999, serve(t, map[string]reply{
		"/api/cptec/v1/clima/previsao/99999999": {status: 404},
	}))
	if err != nil || none != nil {
		t.Errorf("Cptec for 404 = %v, %v; want nil, nil", none, err)
	}
	_, err = brasilapi.Cptec(context.Background(), 0)
	wantRefusal(t, err, apis.KindInvalidArgument, "cityId", "brasilApi.R19")
	_, err = brasilapi.Cptec(context.Background(), 1<<53)
	wantRefusal(t, err, apis.KindInvalidArgument, "cityId", "brasilApi.R19")
}

func TestCptecShapeErrors(t *testing.T) {
	t.Parallel()
	for _, body := range []string{
		`{"cidade":"São Paulo","estado":"SP","atualizado_em":"2026-12-21","clima":null}`,
		`{"cidade":"São Paulo","estado":"SP","atualizado_em":"2026-12-21","clima":[{"data":"x"}]}`,
		`{"estado":"SP","atualizado_em":"2026-12-21","clima":[]}`,
	} {
		_, err := brasilapi.Cptec(context.Background(), 244, serve(t, one(cptecPath, body)))
		wantKind(t, err, apis.KindUpstream)
	}
}

// TestEveryCallRefusesABadOption checks the client options of each call: a timeout of 0 is invalid_argument before
// any request.
func TestEveryCallRefusesABadOption(t *testing.T) {
	t.Parallel()
	bad := apis.WithTimeout(0)
	ctx := context.Background()
	_, err := brasilapi.Banks(ctx, bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Cnpj(ctx, "00000000000191", bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Ddd(ctx, "11", bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Holidays(ctx, 2026, bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Fipe(ctx, bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Isbn(ctx, "9788535902778", bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Ncm(ctx, "84713012", bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.PixParticipants(ctx, bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.RegistroBrAvailability(ctx, "exemplo.com.br", bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Rates(ctx, bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = brasilapi.Cptec(ctx, 244, bad)
	wantKind(t, err, apis.KindInvalidArgument)
}

func TestFipeIsNotSpecifiedForPrices(t *testing.T) {
	t.Parallel()
	_, err := brasilapi.Fipe(context.Background(), serve(t, map[string]reply{fipePath: {status: 500}}))
	wantKind(t, err, apis.KindUpstream)
}
