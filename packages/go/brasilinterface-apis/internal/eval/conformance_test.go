package eval_test

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"io/fs"
	"maps"
	"math"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"regexp"
	"strings"
	"testing"
)

// networkDomains are the domains with recorded requests (tools/replay).
var networkDomains = map[string]bool{"bcbSgs": true, "brasilApi": true, "cep": true, "ibge": true}

// retrySlack is how far a retryAfter may differ from the case's, in seconds: a Retry-After date is read a moment
// after the server wrote it.
const retrySlack = 2

// replayCase is one case of spec/cases or tools/replay/cases.
type replayCase struct {
	ID      string         `json:"id"`
	Fn      string         `json:"fn"`
	Args    []any          `json:"args"`
	Options map[string]any `json:"options"`
	Tags    []string       `json:"tags"`
	Fixture string         `json:"fixture"`
	Expect  expectation    `json:"expect"`
}

type expectation struct {
	Returns  any            `json:"returns"`
	Error    map[string]any `json:"error"`
	Matches  *string        `json:"matches"`
	Property any            `json:"property"`
}

// TestConformance runs every network case through Serve against tools/replay/server.py, one parallel subtest per
// case, and judges it as tools/conformance/run.py does. No live service is reached.
func TestConformance(t *testing.T) {
	t.Parallel()
	root := repoRoot(t)
	cases := networkCases(t, root)
	if len(cases) < 80 {
		t.Fatalf("only %d network cases", len(cases))
	}
	port := startReplay(t, root)
	for i := range cases {
		c := &cases[i]
		t.Run(c.ID, func(t *testing.T) {
			t.Parallel()
			runCase(t, c, port)
		})
	}
}

// runCase sends one case to the replay server and reports what does not meet it, or what the server missed.
func runCase(t *testing.T, c *replayCase, port string) {
	t.Helper()
	key := c.ID + "/" + strings.SplitN(c.Fn, ".", 2)[0] + "/" + c.Fixture
	line, err := json.Marshal(map[string]any{"fn": c.Fn, "args": c.Args, "options": replayOptions(c, port, key)})
	must(t, err)
	if reason := judge(c, answer(t, string(line))); reason != "" {
		t.Error(reason)
	}
	if unmet := checkReplay(t, port, key); unmet != "" {
		t.Errorf("unmet requests: %s", unmet)
	}
}

// replayOptions is the case's options with the baseUrl that replays its fixture. A sem-requisicao case that gives
// its own baseUrl keeps it: it must send no request to the replay server.
func replayOptions(c *replayCase, port, key string) map[string]any {
	options := maps.Clone(c.Options)
	if options == nil {
		options = map[string]any{}
	}
	own, hasOwn := options["baseUrl"].(string)
	if c.Fixture == "sem-requisicao" && hasOwn {
		return options
	}
	slash := ""
	if strings.HasSuffix(own, "/") {
		slash = "/"
	}
	options["baseUrl"] = fmt.Sprintf("http://127.0.0.1:%s/%s%s", port, key, slash)
	return options
}

// judge is why a reply does not meet a case, or "" when it does.
func judge(c *replayCase, got map[string]any) string {
	switch {
	case c.Expect.Error != nil:
		return judgeError(c, got)
	case c.Expect.Matches != nil:
		text, ok := got["returns"].(string)
		if !ok || !regexpFull(*c.Expect.Matches).MatchString(text) {
			return fmt.Sprintf("%v does not match /%s/", got, *c.Expect.Matches)
		}
		return ""
	default:
		if !reflect.DeepEqual(got, map[string]any{"returns": c.Expect.Returns}) {
			return fmt.Sprintf("want returns %v, got %v", c.Expect.Returns, got)
		}
		return ""
	}
}

// judgeError checks the kind and function, and retryAfter only when the case names it.
func judgeError(c *replayCase, got map[string]any) string {
	errObj, ok := got["error"].(map[string]any)
	if !ok || errObj["kind"] != c.Expect.Error["kind"] || errObj["function"] != c.Fn {
		return fmt.Sprintf("want error %v from %s, got %v", c.Expect.Error["kind"], c.Fn, got)
	}
	want, named := c.Expect.Error["retryAfter"]
	if !named {
		return ""
	}
	return retryMismatch(want, errObj)
}

// retryMismatch is why the retryAfter of an error does not meet the wanted one: null wants none, a number wants
// that many seconds, to within retrySlack.
func retryMismatch(want any, errObj map[string]any) string {
	have, has := errObj["retryAfter"].(float64)
	w, wanted := want.(float64)
	switch {
	case !wanted && has:
		return fmt.Sprintf("retryAfter %v where none is wanted", have)
	case wanted && (!has || math.Abs(have-w) > retrySlack):
		return fmt.Sprintf("retryAfter %v, want %v", errObj["retryAfter"], want)
	}
	return ""
}

// networkCases is every case of the two network domains that the Go module runs: not the ones conformance.json
// marks n/a, and not the property cases.
func networkCases(t *testing.T, root string) []replayCase {
	t.Helper()
	na := naTags(t)
	var out []replayCase
	for _, dir := range []string{"spec/cases", "tools/replay/cases"} {
		all := casesIn(t, root, dir)
		for i := range all {
			c := &all[i]
			if networkDomains[strings.SplitN(c.Fn, ".", 2)[0]] && c.Expect.Property == nil && !hasAnyTag(c.Tags, na) {
				out = append(out, *c)
			}
		}
	}
	return out
}

// casesIn is every apis case of every JSON file of one directory under root.
func casesIn(t *testing.T, root, dir string) []replayCase {
	t.Helper()
	fsys := os.DirFS(filepath.Join(root, dir))
	files, err := fs.Glob(fsys, "*.json")
	must(t, err)
	out := make([]replayCase, 0, len(files))
	for _, f := range files {
		var doc struct {
			Package string        `json:"package"`
			Cases   []replayCase `json:"cases"`
		}
		b, err := fs.ReadFile(fsys, f)
		must(t, err)
		if err := json.Unmarshal(b, &doc); err != nil {
			t.Fatalf("%s/%s: %v", dir, f, err)
		}
		if doc.Package == "core" { // a split domain has a core file too (DEC-3)
			continue
		}
		out = append(out, doc.Cases...)
	}
	return out
}

func hasAnyTag(tags []string, set map[string]bool) bool {
	for _, tag := range tags {
		if set[tag] {
			return true
		}
	}
	return false
}

// repoRoot is the nearest ancestor of the working directory with spec/cases.
func repoRoot(t *testing.T) string {
	t.Helper()
	dir, err := os.Getwd()
	must(t, err)
	for {
		if info, err := os.Stat(filepath.Join(dir, "spec", "cases")); err == nil && info.IsDir() {
			return dir
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			t.Fatal("spec/cases not found above the working directory")
		}
		dir = parent
	}
}

// startReplay runs tools/replay/server.py from the repo root until the test ends, and returns its port. The server
// stops when its stdin closes.
func startReplay(t *testing.T, root string) string {
	t.Helper()
	cmd := exec.CommandContext(t.Context(), "python3", "-I", "tools/replay/server.py")
	cmd.Dir = root
	stdin, err := cmd.StdinPipe()
	must(t, err)
	stdout, err := cmd.StdoutPipe()
	must(t, err)
	must(t, cmd.Start())
	line, err := bufio.NewReader(stdout).ReadString('\n')
	must(t, err)
	port, ok := strings.CutPrefix(strings.TrimSpace(line), "LISTENING ")
	if !ok {
		t.Fatalf("replay server said %q", line)
	}
	t.Cleanup(func() {
		_ = stdin.Close()
		_ = cmd.Wait()
	})
	return port
}

// checkReplay is what the replay server says a case missed: "" when every recorded request was made.
func checkReplay(t *testing.T, port, key string) string {
	t.Helper()
	req, err := http.NewRequestWithContext(t.Context(), http.MethodGet,
		fmt.Sprintf("http://127.0.0.1:%s/_check/%s", port, key), http.NoBody)
	must(t, err)
	resp, err := http.DefaultClient.Do(req)
	must(t, err)
	defer func() { _ = resp.Body.Close() }()
	b, err := io.ReadAll(resp.Body)
	must(t, err)
	return string(b)
}

// regexpFull is pattern as a regexp that must match the whole text, as the conformance cases mean it.
func regexpFull(pattern string) *regexp.Regexp {
	return regexp.MustCompile(`\A(?:` + pattern + `)\z`)
}

// naTags is the set of tags conformance.json marks n/a for Go.
func naTags(t *testing.T) map[string]bool {
	t.Helper()
	b, err := os.ReadFile("../../conformance.json")
	must(t, err)
	var conf struct {
		NATags []string `json:"na_tags"`
	}
	if err := json.Unmarshal(b, &conf); err != nil {
		t.Fatal(err)
	}
	na := make(map[string]bool, len(conf.NATags))
	for _, tag := range conf.NATags {
		na[tag] = true
	}
	return na
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}
