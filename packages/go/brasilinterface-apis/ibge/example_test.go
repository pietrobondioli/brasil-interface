package ibge_test

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/ibge"
)

func ExampleListStates() {
	// A local server stands in for the IBGE API, so the example runs offline.
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		_, _ = io.WriteString(w, `[{"id":35,"sigla":"SP","nome":"São Paulo",`+
			`"regiao":{"id":3,"sigla":"SE","nome":"Sudeste"}}]`)
	}))
	defer s.Close()

	states, err := ibge.ListStates(context.Background(), apis.WithBaseUrl(s.URL))
	if err != nil {
		_, _ = fmt.Println(err)
		return
	}
	for _, st := range states {
		_, _ = fmt.Println(st.IbgeCode, st.Uf, st.Name, st.Region.Name)
	}
	// Output:
	// 35 SP São Paulo Sudeste
}
