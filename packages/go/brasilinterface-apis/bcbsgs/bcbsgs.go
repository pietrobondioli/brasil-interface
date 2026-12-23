// Package bcbsgs reads Banco Central time series (SGS, bcbSgs.R1 to bcbSgs.R10).
package bcbsgs

import (
	"context"
	"encoding/json"
	"fmt"
	"regexp"
	"slices"
	"strings"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/calendar"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

const (
	function      = "bcbSgs.getSeries"
	selicFunction = "bcbSgs.selic"
	selicCode     = 11 // the daily Selic series (bcbSgs.R11)
	ipcaFunction  = "bcbSgs.ipca"
	ipcaCode      = 433 // the monthly IPCA change series (bcbSgs.R12)
	cdiFunction   = "bcbSgs.cdi"
	cdiCode       = 12 // the daily CDI rate series (bcbSgs.R13)
	baseURL       = "https://api.bcb.gov.br"
	maxCode       = 1<<53 - 1 // the largest whole number JSON readers agree on (bcbSgs.R1)
)

var decimal = regexp.MustCompile(`^-?\d+(\.\d+)?$`)

// SeriesPoint is one value of a series.
type SeriesPoint struct {
	Date  string `json:"date"`  // yyyy-mm-dd
	Value string `json:"value"` // a decimal, as the API writes it
}

// rawPoint is one value of a reply (bcbSgs.R5). Pointers tell a missing key from an empty one.
type rawPoint struct {
	Data  *string `json:"data"`
	Valor *string `json:"valor"`
}

// GetSeries returns the points of series code from startDate to endDate (ISO dates, both included), in date
// order. A range over ten years takes one request per ten years.
//
// Errors: invalid_argument for a code outside 1 to 2^53 - 1 or a start after the end; invalid_input for a date
// that does not exist; not_found for a series that does not exist; the kinds of C-ERR-2 otherwise.
func GetSeries(ctx context.Context, code int64, startDate, endDate string, opts ...apis.Option) ([]SeriesPoint, error) {
	return series(ctx, function, code, startDate, endDate, opts)
}

// Selic returns the daily Selic rate (series 11, % a.d.) from startDate to endDate, both included, in date order
// (bcbSgs.R11). Its checks and errors are those of GetSeries, and its errors name bcbSgs.selic.
func Selic(ctx context.Context, startDate, endDate string, opts ...apis.Option) ([]SeriesPoint, error) {
	return series(ctx, selicFunction, selicCode, startDate, endDate, opts)
}

// Ipca returns the monthly IPCA change (series 433, % in the month) from startDate to endDate, both included, in
// date order (bcbSgs.R12). Its checks and errors are those of GetSeries, and its errors name bcbSgs.ipca.
func Ipca(ctx context.Context, startDate, endDate string, opts ...apis.Option) ([]SeriesPoint, error) {
	return series(ctx, ipcaFunction, ipcaCode, startDate, endDate, opts)
}

// Cdi returns the daily CDI rate (series 12, % a.d.) from startDate to endDate, both included, in date order
// (bcbSgs.R13). Its checks and errors are those of GetSeries, and its errors name bcbSgs.cdi.
func Cdi(ctx context.Context, startDate, endDate string, opts ...apis.Option) ([]SeriesPoint, error) {
	return series(ctx, cdiFunction, cdiCode, startDate, endDate, opts)
}

// series is GetSeries for the spec id fn: the client, then the checks, then one request per window.
func series(ctx context.Context, fn string, code int64, startDate, endDate string,
	opts []apis.Option,
) ([]SeriesPoint, error) {
	c, err := client.New(ctx, fn, baseURL, opts)
	if err != nil {
		return nil, err
	}
	start, end, err := span(fn, code, startDate, endDate)
	if err != nil {
		return nil, err
	}
	points := []SeriesPoint{}
	for _, w := range windows(start, end) {
		path := fmt.Sprintf("/dados/serie/bcdata.sgs.%d/dados?formato=json&dataInicial=%s&dataFinal=%s",
			code, calendar.Brazilian(w[0]), calendar.Brazilian(w[1]))
		got, err := window(ctx, c, path)
		if err != nil {
			return nil, err
		}
		points = append(points, got...)
	}
	slices.SortStableFunc(points, func(a, b SeriesPoint) int { return strings.Compare(a.Date, b.Date) })
	return points, nil
}

// span checks the arguments, in order, before any request: the code, then the two dates (C-SIG-12).
func span(fn string, code int64, startDate, endDate string) (start, end int64, err error) {
	if code < 1 || code > maxCode {
		return 0, 0, client.Refuse(
			fn, apis.KindInvalidArgument, "code", "bcbSgs.R1", "code must be 1 to 2^53 - 1",
		)
	}
	var ok bool
	start, ok = calendar.ParseISO(startDate)
	if !ok {
		return 0, 0, client.Refuse(fn, apis.KindInvalidInput, "startDate", "bcbSgs.R2", "not an ISO date")
	}
	end, ok = calendar.ParseISO(endDate)
	if !ok {
		return 0, 0, client.Refuse(fn, apis.KindInvalidInput, "endDate", "bcbSgs.R2", "not an ISO date")
	}
	if start > end {
		return 0, 0, client.Refuse(
			fn, apis.KindInvalidArgument, "startDate", "bcbSgs.R2", "startDate is after endDate",
		)
	}
	return start, end, nil
}

// windows cuts start to end into pieces of at most ten years (bcbSgs.R3), in date order. A 29 February has no
// same day ten years on, and calendar.Day gives 1 March for it, so the piece ends on 28 February.
func windows(start, end int64) [][2]int64 {
	var out [][2]int64
	for {
		y, m, d := calendar.Civil(start)
		last := calendar.Day(y+10, m, d) - 1
		if last >= end {
			return append(out, [2]int64{start, end})
		}
		out = append(out, [2]int64{start, last})
		start = last + 1
	}
}

// window returns the points of one request. A 404 with an erro object means there are none (bcbSgs.R6, R7).
func window(ctx context.Context, c *client.Client, path string) ([]SeriesPoint, error) {
	reply, err := c.Get(ctx, path)
	if err != nil {
		return nil, err
	}
	if reply.NotFound {
		if hasErro(reply.Body) {
			return []SeriesPoint{}, nil
		}
		return nil, c.Error(apis.KindNotFound, "bcbSgs.R7", "HTTP 404")
	}
	return client.List(c, reply.Body, point)
}

// hasErro reports whether body is a JSON object whose erro key is an object.
func hasErro(body []byte) bool {
	var b struct {
		Erro map[string]any `json:"erro"`
	}
	return json.Unmarshal(body, &b) == nil && b.Erro != nil
}

// point converts a reply value. Its date is dd/mm/yyyy, and its value must be a decimal (bcbSgs.R4, R5).
func point(r rawPoint) (SeriesPoint, bool) {
	if r.Data == nil || r.Valor == nil || !decimal.MatchString(*r.Valor) {
		return SeriesPoint{}, false
	}
	day, ok := calendar.ParseBrazilian(*r.Data)
	if !ok {
		return SeriesPoint{}, false
	}
	return SeriesPoint{Date: calendar.ISO(day), Value: *r.Valor}, true
}
