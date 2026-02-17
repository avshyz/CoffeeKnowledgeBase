# BrianQuan Coffee Transcripts

114 coffee recipes extracted from BrianQuan's YouTube channel.

## Structure

- `index.csv` — manifest of all 375+ YouTube videos. Columns: `filename`, `video_id`, `title`, `url`, `status`. Not all videos contain recipes (gaming, vlogs, etc.).
- `raw_transcripts/` — 375 SRT subtitle files. Filename pattern: `Title [videoID].en.srt`.
- `recipies/` — extracted recipes as markdown, split by brewer:
  - `recipes.md` — index with links to all brewer files
  - `v60.md`, `decent-de1.md`, `orea.md`, etc. — brewers with 5+ recipes get their own file
  - `misc-espresso.md` — espresso recipes from brewers with <5 recipes
  - `misc-pourover.md` — pourover recipes from brewers with <5 recipes

## Data flow

```
raw_transcripts/*.srt → (LLM extraction) → /tmp/brianquan-rewrite-*.json → recipies/*.md
```

Intermediate JSON files in `/tmp/brianquan-rewrite-{category}-{batch}.json` are the source of truth. Regenerate markdown with `python3 /tmp/gen_recipes_split.py`.

## Recipe format

Each recipe has: video title, YouTube link, parameter table (brewer, dose, yield, ratio, grind, temp, time, pours), tags, and numbered step-by-step notes.
