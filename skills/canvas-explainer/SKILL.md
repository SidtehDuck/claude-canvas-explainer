---
name: canvas-explainer
description: Explain a system, codebase, pipeline, project history or concept visually as Obsidian canvases (.canvas, JSON Canvas 1.0) instead of HTML pages. Combines three methods - visual-explainer (figures lead, one claim per figure, plain words), archify (pick the right diagram type, show the full behaviour with its guard, failure and outcome) and understand-anything (map the subject as a knowledge graph of typed nodes and edges, then walk it as a guided tour, every claim backed by evidence). Use when the user asks to explain, visualise, map, illustrate or "walk me through" something, wants a diagram or illustration in Obsidian, or asks for a canvas.
license: MIT (method distilled from nicobailon/visual-explainer MIT, tt-a1i/archify Apache-2.0/MIT, Lum1104/Understand-Anything MIT)
---

# Canvas Explainer

Turn what you know into something the user understands in ten seconds, drawn as Obsidian canvases.
The canvas is the explanation; notes and chat replies are captions.

They render HTML with Node toolchains; this skill keeps their methods and swaps the output for `.canvas` files.

## The pipeline (do these in order)

1. **Understand first (understand-anything).** Build a private map before drawing anything:
   - list the **nodes**: components, files, versions, data, people, decisions. Give each a type, a one-line summary and a source (file:line, doc, run folder, the user's own words);
   - list the **edges** with a verb: `feeds`, `replaces`, `fixes`, `reads`, `triggers`;
   - group nodes into **layers** (input → processing → output; or eras of a history);
   - write a **tour**: the order a newcomer should meet the nodes, 5-9 stops.
   Read the real sources (code, STATUS, docs, run metrics). Never invent a number or a date: if a fact is missing, ask or leave it out.
2. **Pick the diagram type per figure (archify).** One canvas = one question. Choose from the type router below.
3. **Draft each figure in ASCII, then place it on the grid.** Sketch rows and columns first, then convert to coordinates (grid below).
4. **Write the canvas files** with `canvas.py` (builder) or by hand, then run the checker:
   `python3 ~/.claude/skills/canvas-explainer/canvas.py check <file.canvas>...`
   Fix every `ERROR`; read every `WARN`.
5. **Add an index note** (`<Topic>.md`) that links the canvases in tour order (`![[x.canvas]]` embeds work) and states the answer in 1-3 sentences.
6. **Reply** with the answer in 1-3 lines and the absolute paths. Do not recap the steps.

## Show, don't tell (visual-explainer)

1. **One claim per figure.** A canvas, or a group inside it, makes one claim; its title node states the claim as a sentence ("Long runs replaced grains: 8 → 1 switch/s"), not the topic ("Stitching").
2. **First thing seen = the answer.** Top-left of every canvas: a title node with the claim and the key number.
3. **Draw the mechanism, not the name.** "RPM trace → planner simulates 64 candidates → longest fit wins", not a box labelled "planner".
4. **Every edge gets a verb label.** An unlabeled arrow is a missing fact.
5. **Draw the difference.** Before/after: two groups side by side at the same scale; the changed node gets the accent colour.
6. **Every number gets a place**: on the node it measures, or on the edge it changes (`~8 → ~1 /s`).
7. **Cases become small multiples**: the same mini-layout once per case, side by side.
8. **Over ~12 nodes, split**: an overview canvas with 5-8 nodes, and detail canvases linked from it (file nodes pointing at the detail canvas, or `[[links]]` in text).
9. **Quiet ground, one signal**: most nodes uncoloured; one accent for what the reader must look at now.

## Diagram type router (archify)

| Question | Type | Canvas layout |
|---|---|---|
| What is it made of? | architecture | groups = boundaries (process, device, trust); nodes inside; edges with verbs |
| What happens, step by step? | workflow | left → right columns; branch with labelled edges (`if wind`, `else`); show the guard and the failure exit |
| Who talks to whom, in what order? | sequence | one column per actor, time runs down; numbered edge labels `1 reads`, `2 returns` |
| Where does the data go? | dataflow | stages as columns; data artefacts as small nodes between them |
| What states can it be in? | lifecycle | states as nodes, transitions as edges labelled with the trigger; terminal states coloured |
| How did it get here? | timeline | versions/eras left → right on one row; each node: what changed + verdict; a second row for what it caused or broke |
| Where did the time / size go? | waterfall | stacked bars as nodes whose width is proportional to the value (state the scale) |
| What contains what? | tree | parent above children |

Always show the complete behaviour inside the requested scope: the main path, **the decisive guard or failure**, and the outcome. Use short role sublabels (second line in the node) to explain ambiguous nodes. Add 1-3 **cards** (yellow text nodes) for a verified exception, constraint or caveat.

## Words

About 80% of the way to Simplified Technical English: answer first; one idea per sentence, mostly under 20 words; active voice; one term per concept, named by what the reader sees; no idioms, filler or hedges. Spell out an abbreviation once. Quote the user's own verdicts verbatim in quotes where they matter.

## JSON Canvas 1.0 (Obsidian)

```json
{"nodes":[
  {"id":"t","type":"text","x":0,"y":0,"width":400,"height":120,"text":"## Claim\nkey number","color":"4"},
  {"id":"f","type":"file","x":0,"y":200,"width":400,"height":300,"file":"Projects/X/img.png"},
  {"id":"l","type":"link","x":450,"y":200,"width":400,"height":300,"url":"https://..."},
  {"id":"g","type":"group","x":-40,"y":-80,"width":900,"height":640,"label":"Boundary"}],
 "edges":[
  {"id":"e1","fromNode":"t","fromSide":"bottom","toNode":"f","toSide":"top","label":"reads","color":"1"}]}
```
- `type`: text (markdown), file (vault-relative path: note, image, pdf, another .canvas; `subpath` "#Heading" optional), link, group (`label`).
- Sides: `top|right|bottom|left`; `toEnd` defaults to `arrow`, `fromEnd` to `none` (`"both"` = set both ends to arrow).
- Colours: `"1"` red, `"2"` orange, `"3"` yellow, `"4"` green, `"5"` cyan, `"6"` purple, or `"#hex"`.
- Order matters: groups first (drawn below), then nodes. ids unique across nodes and edges.
- File nodes must point at files inside the vault; copy images into the vault first.

**Colour meaning (keep it fixed across a set):** none = neutral; `4` green = kept / works / the answer; `1` red = failed / removed / risk; `3` yellow = card (caveat, constraint); `5` cyan = data / input; `6` purple = the user's verdict or decision; `2` orange = the one hot path or accent. Colour never carries meaning alone: the text says it too (✓ kept, ✗ dropped).

## Grid and sizing

- **Edge labels render centred on the edge, between the nodes.** A labelled arrow between side-by-side nodes needs a gap of about 11.5 px per character + 40 (`label_px`); set the column pitch with `Canvas(col=col_for(labels, w))`. Keep horizontal labels short (1-3 words). Unlabelled neighbours can sit 80 px apart. Rows: ≥ 60 px gap under a labelled vertical edge.
- Text sizing at 100% zoom: about 44 characters per line in a 400-wide node; about 26 px per body line, 40 px per `##` heading line, plus 30 px padding. The checker estimates this and warns on overflow.
- Groups: 40 px padding around their children, 60 px at the top for the label.
- Edges: route along the flow (right side → left side for left-to-right; bottom → top for downward). Avoid edges that cross a node; move the node instead.
- Title node top-left at (0, 0); reading order left → right, top → bottom.

## canvas.py

- `python3 canvas.py check FILE...`: unique ids, edges point at real nodes and sides, file nodes exist in the vault (vault root = nearest parent with `.obsidian/`), overlapping non-group nodes, edge labels hidden behind nodes (ERROR), text overflow, nodes poking out of their group, unlabeled edges (WARN).
- As a library (`sys.path.insert(0, "~/.claude/skills/canvas-explainer")`, `from canvas import Canvas`):
  ```python
  c = Canvas(col=440)                    # column pitch in px
  t = c.text("## Claim\nnumber", col=0, y=0, w=400, color="4")
  a = c.text("step A", col=0, y=200); b = c.text("step B", col=1, y=200)
  c.edge(a, b, "feeds")                   # sides picked from relative position
  c.group("Stage 1", [a, b])              # wraps children with padding
  c.save("~/vault/Projects/X/flow.canvas")
  ```
  `text()` auto-sizes height from the text when `h` is omitted.

## Before delivery

```
□ checker: no ERROR; every WARN read and either fixed or deliberate
□ each canvas: title node states the claim with its key number; every edge has a verb
□ every number traced to a source (code, run metrics, docs, the user's words); nothing invented
□ index note links the canvases in tour order and states the answer
□ reply: answer in 1-3 lines + absolute paths
```
