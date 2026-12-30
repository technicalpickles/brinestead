package site

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io/fs"
	"regexp"
	"slices"
	"strings"
)

// moment is one stop in the farm's story. It names only the fields worth checking here;
// farm.html reads the rest.
type moment struct {
	ID    string   `json:"id"`
	Date  string   `json:"date"`
	What  string   `json:"what"`
	Why   string   `json:"why"`
	Me    string   `json:"me"`
	Here  []string `json:"here"`
	Forge []string `json:"forge"`
	Trip  *struct {
		Who  string `json:"who"`
		From string `json:"from"`
		To   string `json:"to"`
	} `json:"trip"`
}

var (
	places  = []string{"almanac", "mill", "farmhand", "github", "brent", "skift", "home"}
	walkers = []string{"", "code", "timer", "claude", "me", "ride", "phone"}
)

// checkStory fails on a moment the farm could not play.
func checkStory(text []byte) error {
	var story []moment
	if err := json.Unmarshal(text, &story); err != nil {
		return err
	}
	if len(story) == 0 {
		return fmt.Errorf("no moments")
	}
	seen := map[string]bool{}
	for i, m := range story {
		switch {
		case m.ID == "" || seen[m.ID]:
			return fmt.Errorf("moment %d: id %q is empty or used twice", i+1, m.ID)
		case m.Date == "" || m.What == "" || m.Why == "":
			return fmt.Errorf("moment %q: needs a date, a what and a why", m.ID)
		case !slices.Contains([]string{"home", "out", "away"}, m.Me):
			return fmt.Errorf("moment %q: me is %q, want home, out or away", m.ID, m.Me)
		case len(m.Forge) != 2:
			return fmt.Errorf("moment %q: forge needs a before and an after", m.ID)
		case m.Trip == nil:
			return fmt.Errorf("moment %q: has no trip", m.ID)
		case !slices.Contains(walkers, m.Trip.Who):
			return fmt.Errorf("moment %q: nobody called %q can make the trip", m.ID, m.Trip.Who)
		case !slices.Contains(places, m.Trip.From):
			return fmt.Errorf("moment %q: the trip starts at %q, which is not a place", m.ID, m.Trip.From)
		case m.Trip.To != "door" && m.Trip.To != "road":
			return fmt.Errorf("moment %q: the trip ends at %q, want door or road", m.ID, m.Trip.To)
		}
		for _, p := range m.Here {
			if !slices.Contains(places, p) {
				return fmt.Errorf("moment %q: %q is not a place", m.ID, p)
			}
		}
		seen[m.ID] = true
	}
	return nil
}

var (
	// The tweak panel is for working on the story, so visitors don't get it.
	tweak = regexp.MustCompile(`(?s)<!--TWEAK-->.*?<!--/TWEAK-->|/\*TWEAK\*/.*?/\*END TWEAK\*/`)
	// What farm.html leaves for whoever builds the page.
	marker = regexp.MustCompile(`/\*(PEOPLE|SCENE|STORY|HOME|TWEAK|END TWEAK)\*/|<!--/?(FONT|TWEAK)-->`)
)

// farmPage puts the farm's parts together into one page that sits one directory below the front page.
func farmPage(dir fs.FS) ([]byte, error) {
	part := map[string]string{}
	for _, name := range []string{"farm.html", "cast.js", "scene.js", "story.json"} {
		b, err := fs.ReadFile(dir, name)
		if err != nil {
			return nil, err
		}
		part[name] = string(b)
	}
	if err := checkStory([]byte(part["story.json"])); err != nil {
		return nil, fmt.Errorf("story.json: %w", err)
	}
	var story bytes.Buffer
	if err := json.Compact(&story, []byte(part["story.json"])); err != nil {
		return nil, err
	}
	// The end of cast.js is the review page's list of characters.
	people, _, _ := strings.Cut(part["cast.js"], "const CAST=")
	page := strings.NewReplacer(
		"/*PEOPLE*/", people,
		"/*SCENE*/", part["scene.js"],
		"/*STORY*/", strings.ReplaceAll(story.String(), "<", `\u003c`),
		"/*HOME*/", "../",
		"<!--FONT-->", "",
	).Replace(tweak.ReplaceAllString(part["farm.html"], ""))
	if left := marker.FindString(page); left != "" {
		return nil, fmt.Errorf("farm.html: %s was not filled in", left)
	}
	return []byte(page), nil
}
