package brasilapi

// Bank is a bank or payment institution (brasilApi.R5).
type Bank struct {
	Ispb     string `json:"ispb"`
	Name     string `json:"name"`
	Code     *int   `json:"code"` // the COMPE code, or nil for an institution with none
	FullName string `json:"fullName"`
}

// CnpjInfo is a company in the CNPJ register (brasilApi.R4).
type CnpjInfo struct {
	Cnpj      string  `json:"cnpj"`
	LegalName string  `json:"legalName"`
	TradeName string  `json:"tradeName"` // empty when the company has no trade name
	Status    string  `json:"status"`    // for example "ATIVA"
	OpenedOn  *string `json:"openedOn"`  // yyyy-mm-dd, or nil
	City      string  `json:"city"`
	Uf        string  `json:"uf"`
	ZipCode   string  `json:"zipCode"` // eight digits
}

// DddInfo is the UF and the cities of an area code (brasilApi.R7).
type DddInfo struct {
	State  string   `json:"state"`
	Cities []string `json:"cities"` // in the order of the reply
}

// Holiday is a national holiday (brasilApi.R9).
type Holiday struct {
	Date     string `json:"date"` // yyyy-mm-dd
	Name     string `json:"name"`
	Category string `json:"category"` // for example "national"
}

// FipeBrand is a car brand of the FIPE table (brasilApi.R10). The price lookup is not specified (DEC-119).
type FipeBrand struct {
	Code string `json:"code"` // the FIPE brand code, as text
	Name string `json:"name"`
}
