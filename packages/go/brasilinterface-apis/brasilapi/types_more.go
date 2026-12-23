package brasilapi

// IsbnBook is a book by its ISBN-13 (brasilApi.R12).
type IsbnBook struct {
	Isbn      string   `json:"isbn"`
	Title     string   `json:"title"`
	Subtitle  *string  `json:"subtitle"`
	Authors   []string `json:"authors"`
	Publisher *string  `json:"publisher"`
	Year      *int     `json:"year"`
}

// NcmCode is an NCM code of the Mercosur nomenclature, with its validity (brasilApi.R14).
type NcmCode struct {
	Code        string `json:"code"`        // eight digits, without the dots
	Description string `json:"description"` // as the service sends it, HTML markup included
	StartDate   string `json:"startDate"`
	EndDate     string `json:"endDate"` // 9999-12-31 when the code has no end
}

// PixParticipant is an institution that takes part in Pix (brasilApi.R15).
type PixParticipant struct {
	Ispb              string  `json:"ispb"`
	Name              string  `json:"name"`
	ShortName         string  `json:"shortName"`
	Modality          string  `json:"modality"`
	ParticipationType string  `json:"participationType"`
	StartedOn         *string `json:"startedOn"` // yyyy-mm-dd, or nil
}

// DomainAvailability says whether a .br domain is free to register (brasilApi.R17). It is not RDAP (DEC-66).
type DomainAvailability struct {
	Domain    string `json:"domain"` // lower case
	Available bool   `json:"available"`
}

// Rate is a reference rate or index (brasilApi.R18).
type Rate struct {
	Name  string `json:"name"`
	Value string `json:"value"` // a decimal, as the service writes it: "13.75"
}
