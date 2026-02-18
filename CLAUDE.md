# BrianQuan Coffee Transcripts

114 coffee recipes extracted from BrianQuan's YouTube channel.

## Structure

- `index.csv` — manifest of all 375+ YouTube videos. Columns: `filename`, `video_id`, `title`, `url`, `status`. Not all videos contain recipes (gaming, vlogs, etc.).
- `raw_transcripts/` — 375 SRT subtitle files. Filename pattern: `Title [videoID].en.srt`.
- `recipies/` — extracted recipes as markdown, split by brewer:
  - `recipes.md` — index with links to all brewer files
  - **Directory** when multiple files needed (eigenrecipes + recipes, or category splits): `brewer/eigenrecipes.md` + `recipes.md`
  - **Flat file** when single file suffices (no eigenrecipes, no categories): `brewer.md`
  - Directories:
    - `v60/` — `eigenrecipes.md`, `high-agitation.md`, `low-agitation.md`, `misc.md`
    - `hario-switch/` — `eigenrecipes.md`, `recipes.md`
    - `aeropress/` — `eigenrecipes.md`, `recipes.md`
    - `v60-mugen/` — `eigenrecipes.md`, `recipes.md`
    - `espresso/` — `lever.md`, `portable.md`, `machine.md`
  - Flat files: `orea.md`, `decent-de1.md`, `april-brewer.md`, `ufo-dripper.md`, `cafec-deep-27.md`
  - `misc-pourover.md` — pourover recipes from brewers with <5 recipes

## Data flow

```
raw_transcripts/*.srt → (LLM extraction) → /tmp/brianquan-rewrite-*.json → recipies/*.md
```

Intermediate JSON files in `/tmp/brianquan-rewrite-{category}-{batch}.json` are the source of truth. Regenerate markdown with `python3 /tmp/gen_recipes_split.py`.

## Recipe format

Each recipe has: video title, YouTube link, parameter table (brewer, dose, yield, ratio, grind, temp, time, pours), tags, and numbered step-by-step notes.
