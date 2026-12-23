package brasilapi

// CptecDay is one day of a CPTEC forecast (brasilApi.R20).
type CptecDay struct {
	Date      string `json:"date"` // yyyy-mm-dd
	Condition string `json:"condition"`
	Min       *int   `json:"min"`
	Max       *int   `json:"max"`
}

// CptecForecast is the forecast of a CPTEC city (brasilApi.R20).
type CptecForecast struct {
	City      string     `json:"city"`
	State     string     `json:"state"`
	UpdatedOn string     `json:"updatedOn"` // yyyy-mm-dd
	Days      []CptecDay `json:"days"`      // in the order of the reply
}
