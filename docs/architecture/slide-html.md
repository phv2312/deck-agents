[← Architecture](README.md)

# Slide HTML

A slide is one HTML element: `<section class="slide">`. The package `decks/slides/` measures it and shows it. It uses no LLM, so the same input always gives the same result.

## How it works

The model writes only the section. The stylesheet, the theme variables and the page number are not in the section. A **page** adds them. Thus a theme change does not change the HTML of any slide.

The saved deck holds the section of each slide. Nothing else of the page is saved.

```mermaid
flowchart LR
    Section[Section of a slide] --> Pages[DeckPages]
    Theme[Theme palette] --> Pages
    Css[base.css] --> Pages
    Assets[Project pictures] --> Pages
    Pages --> Page[Full HTML page]
```

`DeckPages` also replaces each `assets/<name>` picture source with a data URI. The page is then self-contained.

## The parts

| Class | Job | Code in `decks/slides/` |
|---|---|---|
| `SlideHtml` | Holds one section. Cuts it from a model reply. | `models.py` |
| `Issue` | One problem: `code` and `message`. | `models.py` |
| `SlideMotion` | Reads the steps of a slide and checks its animation. | `motion.py` |
| `LayoutMeasurer` | Lays slides out in Chrome and reports the layout problems. | `measure.py` |
| `SlideRenderer` | Makes a 1280 by 720 PNG of one slide, or of one step of it. | `render.py` |
| `DeckPages` | Makes the full page from sections and a theme. | `pages.py` |
| `Chrome` | Runs headless Chrome through Playwright, with its sandbox and without a network. `playwright install` installs the browser. | `chrome.py` |

## The contract

The writer prompt (`decks/agents/deck/templates/slide_writer.j2`) tells the model these rules. The last column shows what enforces each rule. A rule marked *prompt* has no code that checks it.

| Rule | Detail | Enforced by |
|---|---|---|
| Root | Exactly one `<section>`, with the class `slide`. `slide tint` is a cover. `slide dark` is a closing. | `SlideHtml.parse` |
| Canvas | 1280 by 720 px. Boxes use class `abs` and `left`, `top`, `width`, `height` in `style`. A box must stay inside the canvas. | Chrome measure |
| Zones | The title is `<div class="t">`. The takeaway bar is `<div class="take">`. Nothing else may enter the takeaway zone. | Chrome measure (zone) |
| Frame | A slide that is not `tint` or `dark` needs a title. Its takeaway is optional: the writer adds it only when the plan slide has a `summary`. A `tint` or `dark` slide has no takeaway. | Prompt |
| Colors | Only `var(--token)`. No hex, `rgb()` or `hsl()`. | Prompt |
| Text | Each text is an HTML element. No `<text>` or `<tspan>` inside `<svg>`. The smallest font is 12 px. | Chrome measure (font size only) |
| Tables | A real `<table class="k">`. | Prompt |
| Forbidden | `script`, `style`, `link`, `meta`, `iframe`, `object`, `embed`, `form`, `input`, `button`, `foreignObject`, event attributes, external URLs. | Prompt |
| Pictures | `<img src="assets/<file>">` shows only a picture of the project. | Prompt, and the picture check of the writer |
| Ids | An `id` is unique in the slide. | Prompt |
| Arrows | One `<path>` for each arrow that has a marker. | Prompt |

The layout checks are in `decks/slides/templates/measure.js.j2`: the canvas, the takeaway zone, the font size, and overlaps. An `<svg>` is in the takeaway zone when a shape that it draws is in it, not its box.

## Animated slides

A slide can play 2 to 5 steps. The plan gives the steps in `content.motion`. A slide without steps
is static, and this is the default.

| Rule | Detail | Enforced by |
|---|---|---|
| Steps | The section has `data-steps="N"`, the number of steps of the plan. | `SlideMotion` |
| Time | Step k starts at second 3 x (k - 1). An animation starts and ends inside one step. It has `dur`, `attributeName` and `fill="freeze"`. | `SlideMotion` |
| Animation | SVG `animate`, `animateTransform`, `animateMotion` and `set`. No CSS animation and no script. | `SlideMotion` |
| One play | No `repeatCount` and no `repeatDur`. | `SlideMotion` |
| Colors | No animation of a color: a browser ignores `var()` there. Animate the opacity of a second shape. | `SlideMotion` |
| Texts | `data-step="k"` on an HTML element hides it before step k. | `SlideMotion` |
| Change | Each step has an animation or a text that shows. | `SlideMotion` |

The browser app controls the time. The page of a slide runs no script of the slide: each frame of the app has the
same origin and no `allow-scripts`. The app reads it, moves the time of each `<svg>`, and hides the later texts with a
`<style>` outside the section. Thus a save never holds the state of the player. Each view of a slide
stands at its last step until the user plays it.

The measure checks each step. It runs after the page loads, because the time of a drawing starts then.
For a shape inside an `<svg>`, it checks only the takeaway zone. The renderer makes one picture for each step.

## The checks

```mermaid
flowchart TD
    Reply[Model reply] --> Parse{Has a section?}
    Parse -->|no| Fail[Issue: root]
    Parse -->|yes| Motion[SlideMotion]
    Motion --> Err1{Error?}
    Err1 -->|yes| Back
    Err1 -->|no| Chrome[LayoutMeasurer]
    Chrome --> Err2{Error?}
    Err2 -->|yes| Back[Issues go back to the writer]
    Err2 -->|no| Reviewer[SlideReviewer]
    Reviewer --> Done[Slide is accepted]
```

A step runs only when the earlier steps found no error. `LayoutMeasurer` (`decks/slides/measure.py`) runs the measure.

## Rules that must stay true

| Rule | Reason |
|---|---|
| The saved deck never holds a page number or a data URI. | The page adds them. |
| A slide is untrusted HTML. No code filters a script, an event attribute or an outside URL on a write. | The editor `iframe` has no scripts, but an outside URL still loads there. The Chrome of the server opens each slide to measure and render it. That Chrome resolves no host and sends no direct UDP. The Content Security Policy of the page runs only the script of the server and loads only inline styles and data URIs, so a slide reaches no network and no local file. The page renames a `<meta>` tag of a slide to `<x-meta>`, which does nothing, because a refresh tag leaves the page and the policy does not stop it. |
| `decks/slides/` does not import the API or the agents. | The package stays deterministic and easy to test. |
| Chrome is a required dependency of the generation. | The measure and the reviewer cannot run without it. |
