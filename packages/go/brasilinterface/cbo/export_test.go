package cbo

// Rows returns the table as records, in order, so a test can check every row.
func Rows() []Info {
	out := make([]Info, len(cbo))
	for i, r := range cbo {
		out[i] = Info{Code: r.code, Title: r.title}
	}
	return out
}
