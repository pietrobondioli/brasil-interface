package brasilapi_test

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/brasilapi"
)

func ExampleDdd() {
	// A local server stands in for BrasilAPI, so the example runs offline.
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		_, _ = io.WriteString(w, `{"state":"SP","cities":["EMBU","SUZANO"]}`)
	}))
	defer s.Close()

	info, err := brasilapi.Ddd(context.Background(), "11", apis.WithBaseUrl(s.URL))
	if err != nil {
		_, _ = fmt.Println(err)
		return
	}
	_, _ = fmt.Println(info.State, info.Cities)
	// Output:
	// SP [EMBU SUZANO]
}
