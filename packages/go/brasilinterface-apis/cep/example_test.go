package cep_test

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/cep"
)

func ExampleGetAddressInfo() {
	// A local server stands in for BrasilAPI, so the example runs offline.
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		_, _ = io.WriteString(w, `{"cep":"01001000","state":"SP","city":"São Paulo",`+
			`"neighborhood":"Sé","street":"Praça da Sé"}`)
	}))
	defer s.Close()

	addr, err := cep.GetAddressInfo(context.Background(), "01001-000",
		cep.WithProvider(cep.ProviderBrasilAPI), apis.WithBaseUrl(s.URL))
	if err != nil {
		_, _ = fmt.Println(err)
		return
	}
	_, _ = fmt.Println(addr.Cep, addr.Uf, addr.City)
	// Output:
	// 01001000 SP São Paulo
}
