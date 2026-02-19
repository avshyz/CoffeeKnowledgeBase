"""Extract coffee recipes from YouTube transcripts using Claude API.

Usage:
    uv run python3 extract_recipes.py --youtuber lancehedrick
    uv run python3 extract_recipes.py --youtuber jameshoffmann
    uv run python3 extract_recipes.py --youtuber lancehedrick --resume  # skip already-processed videos
"""

import argparse, csv, json, os, re, time, sys
from pathlib import Path

import anthropic

basedir = Path(__file__).parent
MODEL = "claude-haiku-4-5-20251001"
BATCH_SIZE = 10  # recipes per output JSON file
MAX_CONCURRENT = 5

# ── VTT/SRT parsing ──────────────────────────────────────────────────────────

def parse_subtitle_file(path: str) -> str:
    """Parse VTT or SRT file into plain text, stripping timestamps and tags."""
    with open(path, encoding='utf-8', errors='replace') as f:
        content = f.read()

    lines = content.split('\n')
    text_lines = []
    seen = set()

    for line in lines:
        line = line.strip()
        # Skip VTT header, sequence numbers, timestamps
        if not line or line == 'WEBVTT' or line.startswith('Kind:') or line.startswith('Language:'):
            continue
        if re.match(r'^\d+$', line):
            continue
        if re.match(r'\d{2}:\d{2}:\d{2}', line):
            continue
        # Strip VTT inline tags like <00:00:01.040><c> word</c>
        line = re.sub(r'<[^>]+>', '', line)
        line = line.strip()
        if line and line not in seen:
            seen.add(line)
            text_lines.append(line)

    return ' '.join(text_lines)


# ── Extraction prompt ─────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a coffee recipe extraction assistant. You analyze YouTube video transcripts and extract specific coffee brewing recipes.

A "recipe" means the video demonstrates or explains a specific brewing method with concrete parameters (dose, ratio, grind, temperature, technique steps, etc.).

Videos that are NOT recipes include: reviews, vlogs, shop tours, gear comparisons without brewing, taste tests without recipes, opinion pieces, travel content, unboxing, general coffee science without a specific recipe.

For each recipe found, extract these fields:
- video_title: the video title (provided)
- video_id: the YouTube video ID (provided)
- brewer: the specific brewing device used (e.g., "V60", "AeroPress", "Flair 58", "Hario Switch")
- dose: coffee dose (e.g., "15g", "18g")
- yield: water or output weight (e.g., "250g", "36g for espresso")
- ratio: brew ratio (e.g., "1:15", "1:2")
- grind: grind size description (e.g., "medium-fine", "fine espresso")
- temp: water temperature (e.g., "96C", "boiling", "200F")
- time: total brew time (e.g., "3:30", "~25s")
- pours: number of pours/stages (integer or null)
- notes: step-by-step numbered instructions. Be detailed and specific.
- tags: array of lowercase tags (e.g., ["pourover", "v60", "high-agitation", "iced"]). Include the brewer type, brew method category (pourover/espresso/immersion), and any technique tags.

If a video contains MULTIPLE distinct recipes (e.g., "3 V60 recipes"), extract each as a separate recipe object.

Set fields to null if not mentioned. Always include notes with numbered steps.

Respond with a JSON array of recipe objects. If the video contains NO recipe, respond with an empty array: []"""


def build_user_prompt(video_title: str, video_id: str, transcript: str) -> str:
    # Truncate very long transcripts
    if len(transcript) > 15000:
        transcript = transcript[:15000] + "\n[transcript truncated]"

    return f"""Video title: {video_title}
Video ID: {video_id}

Transcript:
{transcript}

Extract all coffee brewing recipes from this transcript. Return a JSON array (empty if no recipes found)."""


# ── Main extraction ───────────────────────────────────────────────────────────

def get_videos_for_youtuber(youtuber: str) -> list[dict]:
    """Read index.csv and return videos with status=ok for given youtuber."""
    videos = []
    with open(basedir / 'index.csv') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['youtuber'] == youtuber and row['status'] == 'ok':
                videos.append(row)
    return videos


def get_already_extracted(youtuber: str) -> set[str]:
    """Return set of video_ids already extracted."""
    outdir = basedir / 'extracted_json' / youtuber
    extracted = set()
    if not outdir.exists():
        return extracted
    for f in outdir.glob('*.json'):
        try:
            for r in json.loads(f.read_text()):
                extracted.add(r['video_id'])
        except (json.JSONDecodeError, KeyError):
            pass
    return extracted


def extract_single(client: anthropic.Anthropic, video: dict, youtuber: str) -> list[dict]:
    """Extract recipes from a single video transcript."""
    transcript_dir = basedir / 'raw_transcripts' / youtuber
    transcript_path = transcript_dir / video['filename']

    if not transcript_path.exists():
        return []

    transcript = parse_subtitle_file(str(transcript_path))
    if len(transcript) < 100:
        return []

    prompt = build_user_prompt(video['title'], video['video_id'], transcript)

    for attempt in range(3):
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.content[0].text.strip()

            # Extract JSON from response (may be wrapped in markdown code block)
            if text.startswith('```'):
                text = re.sub(r'^```(?:json)?\n?', '', text)
                text = re.sub(r'\n?```$', '', text)

            recipes = json.loads(text)
            if not isinstance(recipes, list):
                recipes = [recipes]

            # Add youtuber field
            for r in recipes:
                r['youtuber'] = youtuber

            return recipes

        except anthropic.RateLimitError:
            wait = 2 ** attempt * 10
            print(f"  Rate limited, waiting {wait}s...")
            time.sleep(wait)
        except (json.JSONDecodeError, anthropic.APIError) as e:
            if attempt < 2:
                print(f"  Error on {video['video_id']}: {e}, retrying...")
                time.sleep(2)
            else:
                print(f"  Failed after 3 attempts: {video['video_id']}: {e}")
                return []

    return []


def main():
    parser = argparse.ArgumentParser(description='Extract recipes from YouTube transcripts')
    parser.add_argument('--youtuber', required=True, help='Youtuber slug')
    parser.add_argument('--resume', action='store_true', help='Skip already-extracted videos')
    parser.add_argument('--limit', type=int, help='Max videos to process (for testing)')
    args = parser.parse_args()

    youtuber = args.youtuber
    outdir = basedir / 'extracted_json' / youtuber
    outdir.mkdir(parents=True, exist_ok=True)

    client = anthropic.Anthropic()

    videos = get_videos_for_youtuber(youtuber)
    print(f"Found {len(videos)} videos for {youtuber}")

    if args.resume:
        already = get_already_extracted(youtuber)
        videos = [v for v in videos if v['video_id'] not in already]
        print(f"Skipping {len(already)} already-extracted, {len(videos)} remaining")

    if args.limit:
        videos = videos[:args.limit]
        print(f"Limited to {args.limit} videos")

    # Find next batch number
    existing_batches = list(outdir.glob('batch-*.json'))
    next_batch = len(existing_batches) + 1

    all_recipes = []
    batch_recipes = []
    total_recipes = 0
    skipped = 0

    for i, video in enumerate(videos):
        print(f"[{i+1}/{len(videos)}] {video['title'][:60]}...", end=' ', flush=True)

        recipes = extract_single(client, video, youtuber)

        if recipes:
            batch_recipes.extend(recipes)
            total_recipes += len(recipes)
            print(f"→ {len(recipes)} recipe(s)")
        else:
            skipped += 1
            print(f"→ skip")

        # Save batch
        if len(batch_recipes) >= BATCH_SIZE:
            batch_file = outdir / f'batch-{next_batch:02d}.json'
            batch_file.write_text(json.dumps(batch_recipes, indent=2, ensure_ascii=False))
            print(f"  Saved {len(batch_recipes)} recipes → {batch_file.name}")
            all_recipes.extend(batch_recipes)
            batch_recipes = []
            next_batch += 1

    # Save remaining
    if batch_recipes:
        batch_file = outdir / f'batch-{next_batch:02d}.json'
        batch_file.write_text(json.dumps(batch_recipes, indent=2, ensure_ascii=False))
        print(f"  Saved {len(batch_recipes)} recipes → {batch_file.name}")
        all_recipes.extend(batch_recipes)

    print(f"\nDone: {total_recipes} recipes extracted, {skipped} videos skipped")


if __name__ == '__main__':
    main()
