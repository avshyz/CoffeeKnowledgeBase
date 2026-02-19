# Coffee Recipe Transcripts

Multi-youtuber coffee recipe extraction project. Currently: BrianQuan (114 recipes).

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
  - `espresso/` — `lever.md`, `portable.md`, `machine.md`
  - `misc-pourover.md` — pourover recipes from brewers with <5 recipes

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

## Recipe format

Each recipe has: video title, YouTube link, parameter table (brewer, dose, yield, ratio, grind, temp, time, pours), tags, and numbered step-by-step notes.
