package site

import (
	"path/filepath"
	"strings"
	"testing"
)

func TestFarmPageTellsTheStory(t *testing.T) {
	out := built(t)
	farm := read(t, filepath.Join(out, "farm", "index.html"))
	for _, want := range []string{"Seven calls fail at Brent", "Welcome to brinestead", `href="../"`} {
		if !strings.Contains(farm, want) {
			t.Errorf("the farm does not have %q", want)
		}
	}
	for _, no := range []string{"Tweak this moment", "localStorage", "const CAST="} {
		if strings.Contains(farm, no) {
			t.Errorf("the farm still has %q, which is only for working on it", no)
		}
	}
	if index := read(t, filepath.Join(out, "index.html")); !strings.Contains(index, `href="farm/"`) {
		t.Error("the front page does not link to the farm")
	}
}

func TestCheckStory(t *testing.T) {
	const good = `{"id":"a","date":"Nov 10","what":"x","why":"y","me":"home","here":["mill"],"forge":["","!"],"trip":{"who":"code","from":"almanac","to":"door"}}`
	if err := checkStory([]byte("[" + good + "]")); err != nil {
		t.Fatalf("a good story fails: %v", err)
	}
	for name, bad := range map[string]string{
		"empty":           "[]",
		"same id twice":   "[" + good + "," + good + "]",
		"no why":          "[" + strings.Replace(good, `"why":"y"`, `"why":""`, 1) + "]",
		"unknown walker":  "[" + strings.Replace(good, `"who":"code"`, `"who":"dog"`, 1) + "]",
		"unknown place":   "[" + strings.Replace(good, `["mill"]`, `["barn"]`, 1) + "]",
		"one forge state": "[" + strings.Replace(good, `["","!"]`, `["!"]`, 1) + "]",
	} {
		if err := checkStory([]byte(bad)); err == nil {
			t.Errorf("%s: passed, want an error", name)
		}
	}
}
