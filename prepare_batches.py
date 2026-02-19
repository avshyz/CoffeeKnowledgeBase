"""Clean VTT/SRT files and bundle into batch files for agent processing."""

import csv, os, re, sys
from pathlib import Path

basedir = Path(__file__).parent

def parse_subtitle_file(path: str) -> str:
    with open(path, encoding='utf-8', errors='replace') as f:
        content = f.read()
    lines = content.split('\n')
    text_lines = []
    seen = set()
    for line in lines:
        line = line.strip()
        if not line or line == 'WEBVTT' or line.startswith('Kind:') or line.startswith('Language:'):
            continue
        if re.match(r'^\d+$', line):
            continue
        if re.match(r'\d{2}:\d{2}:\d{2}', line):
            continue
        line = re.sub(r'<[^>]+>', '', line)
        line = line.strip()
        if line and line not in seen:
            seen.add(line)
            text_lines.append(line)
    return ' '.join(text_lines)


def main():
    youtuber = sys.argv[1]
    batch_size = int(sys.argv[2]) if len(sys.argv) > 2 else 25

    # Read videos from index
    videos = []
    with open(basedir / 'index.csv') as f:
        for row in csv.DictReader(f):
            if row['youtuber'] == youtuber and row['status'] == 'ok' and row['filename']:
                videos.append(row)

    print(f"{youtuber}: {len(videos)} videos with transcripts")

    batch_dir = basedir / 'tmp_batches' / youtuber
    batch_dir.mkdir(parents=True, exist_ok=True)

    batch_num = 1
    batch_content = []
    batch_count = 0

    for v in videos:
        transcript_path = basedir / 'raw_transcripts' / youtuber / v['filename']
        if not transcript_path.exists():
            continue

        text = parse_subtitle_file(str(transcript_path))
        if len(text) < 50:
            continue

        # Truncate very long transcripts
        if len(text) > 12000:
            text = text[:12000] + " [truncated]"

        batch_content.append(f"=== VIDEO: {v['title']} | ID: {v['video_id']} ===\n{text}\n")
        batch_count += 1

        if batch_count >= batch_size:
            out_path = batch_dir / f'batch-{batch_num:02d}.txt'
            out_path.write_text('\n'.join(batch_content))
            print(f"  {out_path.name}: {batch_count} transcripts")
            batch_content = []
            batch_count = 0
            batch_num += 1

    if batch_content:
        out_path = batch_dir / f'batch-{batch_num:02d}.txt'
        out_path.write_text('\n'.join(batch_content))
        print(f"  {out_path.name}: {batch_count} transcripts")
        batch_num += 1

    print(f"Created {batch_num - 1} batch files in {batch_dir}")


if __name__ == '__main__':
    main()
