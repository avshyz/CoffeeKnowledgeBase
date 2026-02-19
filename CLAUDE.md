# Coffee Recipe Transcripts

Multi-youtuber coffee recipe extraction project. BrianCuan (114), Lance Hedrick (79), James Hoffmann (49).

## Structure

Everything is namespaced by youtuber slug:

- `index.csv` — manifest of all videos. Columns: `youtuber`, `filename`, `video_id`, `title`, `url`, `status`.
- `raw_transcripts/{youtuber}/*.srt` — SRT subtitle files per youtuber.
- `extracted_json/{youtuber}/*.json` — extracted recipe JSON per youtuber.
- `recipies/recipes.md` — top-level index linking to each youtuber.
- `recipies/{youtuber}/` — per-youtuber recipe markdown:
  - `recipes.md` — per-youtuber index
  - **Directory** for brewers with eigenrecipes or category splits: `brewer/eigenrecipes.md` + `recipes.md`
  - **Flat file** for simple brewers: `brewer.md`
  - `espresso/` — `lever.md`, `portable.md`, `machine.md`, optionally `eigenrecipes.md`
  - `misc-pourover.md` — pourover recipes from brewers with <5 recipes
- `recipies/eigenrecipes/` — cross-youtuber consensus eigenrecipes (v60.md, aeropress.md, espresso.md)

## Adding a new youtuber

1. Add SRT files to `raw_transcripts/{slug}/`
2. Run LLM extraction → `extracted_json/{slug}/*.json` (each recipe object should have `"youtuber": "{slug}"`)
3. Add entry to `YOUTUBERS` dict in `gen_recipes_split.py` with json_files, force_own_file, has_eigenrecipes, category_splits, misc_split
4. Add rows to `index.csv` with the youtuber column
5. Run `python3 gen_recipes_split.py` (or `--youtuber {slug}` for just one)

## Data flow

```
raw_transcripts/{youtuber}/*.srt → (LLM extraction) → extracted_json/{youtuber}/*.json → recipies/{youtuber}/*.md
```

## CLI

```
python3 gen_recipes_split.py                    # regenerate all youtubers
python3 gen_recipes_split.py --youtuber slug    # regenerate one youtuber
```

## Eigenrecipes

Distilled canonical recipes per brewer. Two layers:

1. **Per-youtuber** (`recipies/{youtuber}/{brewer}/eigenrecipes.md`) — synthesized from that youtuber's individual recipes. Brewer must be in `has_eigenrecipes` set in gen script.
2. **Cross-youtuber** (`recipies/eigenrecipes/{brewer}.md`) — consensus comparing approaches across youtubers for the same brewer. Auto-linked in top-level index.

The gen script preserves eigenrecipes.md files during regeneration (backs up before cleaning, restores after).

### Eigenrecipe format

No emojis. Use `->` for arrows, plain `C` not `°C`. Example:

```
# V60 Eigenrecipes

2 core V60 recipes. Most individual video recipes are variations of these.

---

**High Agitation V60**
15g / 255ml (1:17)
- 60g bloom, aggressive kettle pour. WWDT to saturate
- 1:00 -> ~170g, aggressive pour close to bed (15-20ml/s)
- When water drops near bed -> 255g, same aggressive pour
- Swirl and tap

Fine grind. 94-100C. Fast-flow filters (T90, XBloom). ~3:00-3:30 total.
High agitation = sweetness. WWDT = acidity + clarity. Target 20%+ EY.
For processed coffees, drop temp to 92-93C.
[Source 1](url) [Source 2](url) [Source 3](url)
```

Rules:
- `# Brewer Eigenrecipes` title, brief intro with recipe count
- `---` separates each eigenrecipe
- **Bold name**, dose/yield/ratio on same line
- Bullet-point timed steps with `->` for timestamps
- Variants indented or noted inline
- Terse closing notes (grind, temp, tips) — no full sentences needed
- Source links (YouTube URLs) at end of each eigenrecipe
- Cross-youtuber docs use comparison tables and attribute differences per youtuber

## Recipe format

Each recipe has: video title, YouTube link, parameter table (brewer, dose, yield, ratio, grind, temp, time, pours), tags, and numbered step-by-step notes.
