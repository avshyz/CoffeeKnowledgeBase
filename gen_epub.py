#!/usr/bin/env python3
"""Generate coffee-recipes.epub from the recipies/ markdown files.

Organizes recipes by brewing method (not by youtuber). Each chapter leads
with eigenrecipes (cross-youtuber first, then per-youtuber), followed by
all individual recipes for that brewer merged across youtubers.
"""

import os
import re
from pathlib import Path

from ebooklib import epub
import markdown

BASE = Path(__file__).parent / "recipies"
YOUTUBERS = ["briancuan", "lancehedrick", "jameshoffmann"]
YOUTUBER_LABELS = {
    "briancuan": "BrianCuan",
    "lancehedrick": "Lance Hedrick",
    "jameshoffmann": "James Hoffmann",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def read_md(path: Path) -> str:
    """Read markdown file, return content or empty string if missing."""
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def md_to_html(md_text: str) -> str:
    """Convert markdown to HTML."""
    return markdown.markdown(md_text, extensions=["tables", "fenced_code"])


def count_recipes(md_text: str) -> int:
    """Count individual recipes in markdown by counting ### headings."""
    return len(re.findall(r"^### ", md_text, re.MULTILINE))


def make_chapter(book: epub.EpubBook, chapter_id: str, title: str,
                 body_md: str, order: int) -> epub.EpubHtml:
    """Create an EPUB chapter from markdown content."""
    ch = epub.EpubHtml(
        title=title,
        file_name=f"ch_{order:02d}_{chapter_id}.xhtml",
        lang="en",
    )
    html = md_to_html(body_md)
    ch.content = f"<html><body>{html}</body></html>"
    book.add_item(ch)
    return ch


# ---------------------------------------------------------------------------
# Content collectors — one per chapter type
# ---------------------------------------------------------------------------

def collect_v60() -> tuple[str, int]:
    """V60 chapter: cross-eigen + per-youtuber eigens + individual recipes."""
    parts = []
    recipe_count = 0

    # Cross-youtuber eigenrecipe
    cross = read_md(BASE / "eigenrecipes" / "v60.md")
    if cross:
        parts.append(cross)

    # Per-youtuber eigenrecipes
    for yt in YOUTUBERS:
        eigen = read_md(BASE / yt / "v60" / "eigenrecipes.md")
        if eigen:
            parts.append(f"\n\n---\n\n## {YOUTUBER_LABELS[yt]} — V60 Eigenrecipes\n\n"
                         + _strip_title(eigen))

    # Individual recipes
    parts.append("\n\n---\n\n# Individual V60 Recipes\n")
    for yt in YOUTUBERS:
        label = YOUTUBER_LABELS[yt]
        # BrianCuan has split files: high-agitation, low-agitation, misc
        for fname in ["recipes.md", "high-agitation.md", "low-agitation.md", "misc.md"]:
            content = read_md(BASE / yt / "v60" / fname)
            if content:
                rc = count_recipes(content)
                recipe_count += rc
                parts.append(f"\n## {label}\n\n" + _strip_title(content))

    # V60 Mugen (BrianCuan only)
    mugen_eigen = read_md(BASE / "briancuan" / "v60-mugen" / "eigenrecipes.md")
    mugen_recipes = read_md(BASE / "briancuan" / "v60-mugen" / "recipes.md")
    if mugen_eigen or mugen_recipes:
        parts.append("\n\n---\n\n# V60 Mugen\n")
        if mugen_eigen:
            parts.append(mugen_eigen)
        if mugen_recipes:
            rc = count_recipes(mugen_recipes)
            recipe_count += rc
            parts.append("\n## Individual V60 Mugen Recipes\n\n" + _strip_title(mugen_recipes))

    return "\n".join(parts), recipe_count


def collect_aeropress() -> tuple[str, int]:
    parts = []
    recipe_count = 0

    cross = read_md(BASE / "eigenrecipes" / "aeropress.md")
    if cross:
        parts.append(cross)

    for yt in YOUTUBERS:
        eigen = read_md(BASE / yt / "aeropress" / "eigenrecipes.md")
        if eigen:
            parts.append(f"\n\n---\n\n## {YOUTUBER_LABELS[yt]} — AeroPress Eigenrecipes\n\n"
                         + _strip_title(eigen))

    parts.append("\n\n---\n\n# Individual AeroPress Recipes\n")
    for yt in YOUTUBERS:
        content = read_md(BASE / yt / "aeropress" / "recipes.md")
        if content:
            rc = count_recipes(content)
            recipe_count += rc
            parts.append(f"\n## {YOUTUBER_LABELS[yt]}\n\n" + _strip_title(content))

    return "\n".join(parts), recipe_count


def collect_espresso_sub(sub: str, title: str) -> tuple[str, int]:
    """Collect espresso subcategory (lever/machine/portable)."""
    parts = []
    recipe_count = 0

    # Cross-youtuber eigenrecipe — the full espresso.md covers all subcategories
    # We include it only for the lever chapter (first), others get a reference
    cross = read_md(BASE / "eigenrecipes" / "espresso.md")
    if cross and sub == "lever":
        parts.append(cross)
    elif cross:
        parts.append(f"*See the Espresso (Lever) chapter for the full cross-youtuber espresso eigenrecipes.*\n")

    # Per-youtuber espresso eigenrecipes
    for yt in YOUTUBERS:
        eigen = read_md(BASE / yt / "espresso" / "eigenrecipes.md")
        if eigen:
            parts.append(f"\n\n---\n\n## {YOUTUBER_LABELS[yt]} — Espresso Eigenrecipes\n\n"
                         + _strip_title(eigen))

    # Individual recipes for this subcategory
    parts.append(f"\n\n---\n\n# Individual {title} Recipes\n")
    for yt in YOUTUBERS:
        content = read_md(BASE / yt / "espresso" / f"{sub}.md")
        if content:
            rc = count_recipes(content)
            recipe_count += rc
            parts.append(f"\n## {YOUTUBER_LABELS[yt]}\n\n" + _strip_title(content))

    return "\n".join(parts), recipe_count


def collect_espresso_machine_generic() -> tuple[str, int]:
    """Generic espresso machine recipes (LH + JH)."""
    parts = []
    recipe_count = 0

    cross = read_md(BASE / "eigenrecipes" / "espresso-machine-generic.md")
    if cross:
        parts.append(cross)

    for yt in YOUTUBERS:
        eigen = read_md(BASE / yt / "espresso-machine-generic" / "eigenrecipes.md")
        if eigen:
            parts.append(f"\n\n---\n\n## {YOUTUBER_LABELS[yt]} — Machine Eigenrecipes\n\n"
                         + _strip_title(eigen))

    parts.append("\n\n---\n\n# Individual Espresso Machine (Generic) Recipes\n")
    for yt in YOUTUBERS:
        content = read_md(BASE / yt / "espresso-machine-generic" / "recipes.md")
        if content:
            rc = count_recipes(content)
            recipe_count += rc
            parts.append(f"\n## {YOUTUBER_LABELS[yt]}\n\n" + _strip_title(content))

    return "\n".join(parts), recipe_count


def collect_simple_brewer(slug: str, display_name: str,
                          youtubers: list[str] | None = None) -> tuple[str, int]:
    """Collect for brewers that have eigenrecipes + recipes in a directory."""
    parts = []
    recipe_count = 0
    yts = youtubers or YOUTUBERS

    # Cross-youtuber eigenrecipe (if exists)
    cross = read_md(BASE / "eigenrecipes" / f"{slug}.md")
    if cross:
        parts.append(cross)

    # Per-youtuber eigenrecipes
    for yt in yts:
        eigen = read_md(BASE / yt / slug / "eigenrecipes.md")
        if eigen:
            parts.append(f"\n\n---\n\n## {YOUTUBER_LABELS[yt]} — {display_name} Eigenrecipes\n\n"
                         + _strip_title(eigen))

    # Individual recipes
    parts.append(f"\n\n---\n\n# Individual {display_name} Recipes\n")
    for yt in yts:
        label = YOUTUBER_LABELS[yt]
        # Check directory form first
        content = read_md(BASE / yt / slug / "recipes.md")
        if not content:
            # Flat file form
            content = read_md(BASE / yt / f"{slug}.md")
        if content:
            rc = count_recipes(content)
            recipe_count += rc
            parts.append(f"\n## {label}\n\n" + _strip_title(content))

    return "\n".join(parts), recipe_count


def collect_misc_pourover() -> tuple[str, int]:
    """Misc pourover from all youtubers + flat-file single-brewer recipes."""
    parts = []
    recipe_count = 0

    parts.append("# Other Pourover Methods\n\n"
                 "Pourover recipes for brewers with fewer than 5 recipes each, "
                 "collected across all three youtubers.\n")

    # Also include BrianCuan's Cafec Deep 27 flat file
    cafec = read_md(BASE / "briancuan" / "cafec-deep-27.md")
    if cafec:
        rc = count_recipes(cafec)
        recipe_count += rc
        parts.append(f"\n## BrianCuan — Cafec Deep 27\n\n" + _strip_title(cafec))

    # Lance Hedrick's Clever Dripper
    clever = read_md(BASE / "lancehedrick" / "clever-dripper.md")
    if clever:
        rc = count_recipes(clever)
        recipe_count += rc
        parts.append(f"\n## Lance Hedrick — Clever Dripper\n\n" + _strip_title(clever))

    # Misc pourover from each youtuber
    for yt in YOUTUBERS:
        content = read_md(BASE / yt / "misc-pourover.md")
        if content:
            rc = count_recipes(content)
            recipe_count += rc
            parts.append(f"\n---\n\n## {YOUTUBER_LABELS[yt]} — Misc Pourover\n\n"
                         + _strip_title(content))

    return "\n".join(parts), recipe_count


def collect_other_methods() -> tuple[str, int]:
    """French Press, Cold Brew, Cupping, etc. — anything in misc-pourover
    that isn't a pourover, plus standalone files."""
    parts = []
    recipe_count = 0

    parts.append("# Other Brewing Methods\n\n"
                 "French Press, Cold Brew, Cupping, and other non-pourover methods.\n")

    # French Press (JH)
    fp = read_md(BASE / "jameshoffmann" / "french-press.md")
    if fp:
        rc = count_recipes(fp)
        recipe_count += rc
        parts.append(f"\n## James Hoffmann — French Press\n\n" + _strip_title(fp))

    return "\n".join(parts), recipe_count


def _strip_title(md_text: str) -> str:
    """Remove the first # heading from markdown text (to avoid duplicate titles)."""
    lines = md_text.split("\n")
    # Skip leading blank lines, then skip the first # line
    i = 0
    while i < len(lines) and lines[i].strip() == "":
        i += 1
    if i < len(lines) and lines[i].startswith("# "):
        i += 1
    return "\n".join(lines[i:])


# ---------------------------------------------------------------------------
# Chapter definitions
# ---------------------------------------------------------------------------

def build_chapters() -> list[tuple[str, str, str, int]]:
    """Return list of (id, title, markdown_content, recipe_count)."""
    chapters = []

    # 1. V60
    content, rc = collect_v60()
    chapters.append(("v60", "V60", content, rc))

    # 2. AeroPress
    content, rc = collect_aeropress()
    chapters.append(("aeropress", "AeroPress", content, rc))

    # 3. Espresso (Lever)
    content, rc = collect_espresso_sub("lever", "Espresso — Lever")
    chapters.append(("espresso-lever", "Espresso (Lever)", content, rc))

    # 4. Espresso (Machine) — device-specific espresso + generic machine
    content_dev, rc_dev = collect_espresso_sub("machine", "Espresso — Machine")
    content_gen, rc_gen = collect_espresso_machine_generic()
    combined = content_dev + "\n\n---\n\n" + content_gen
    chapters.append(("espresso-machine", "Espresso (Machine)", combined, rc_dev + rc_gen))

    # 5. Espresso (Portable)
    content, rc = collect_espresso_sub("portable", "Espresso — Portable")
    chapters.append(("espresso-portable", "Espresso (Portable)", content, rc))

    # 6. Hario Switch
    content, rc = collect_simple_brewer("hario-switch", "Hario Switch")
    chapters.append(("hario-switch", "Hario Switch", content, rc))

    # 7. Orea (BC only)
    content, rc = collect_simple_brewer("orea", "Orea", ["briancuan"])
    chapters.append(("orea", "Orea", content, rc))

    # 8. April Brewer (BC only)
    content, rc = collect_simple_brewer("april-brewer", "April Brewer", ["briancuan"])
    chapters.append(("april-brewer", "April Brewer", content, rc))

    # 9. Decent DE1 (BC only)
    content, rc = collect_simple_brewer("decent-de1", "Decent DE1", ["briancuan"])
    chapters.append(("decent-de1", "Decent DE1", content, rc))

    # 10. UFO Dripper (BC only)
    content, rc = collect_simple_brewer("ufo-dripper", "UFO Dripper", ["briancuan"])
    chapters.append(("ufo-dripper", "UFO Dripper", content, rc))

    # 11. OXO Rapid Brewer (LH only)
    content, rc = collect_simple_brewer("oxo-rapid-brewer", "OXO Rapid Brewer", ["lancehedrick"])
    chapters.append(("oxo-rapid-brewer", "OXO Rapid Brewer", content, rc))

    # 12. Moka Pot (JH only)
    content, rc = collect_simple_brewer("moka-pot", "Moka Pot", ["jameshoffmann"])
    chapters.append(("moka-pot", "Moka Pot", content, rc))

    # 13. Other Pourover
    content, rc = collect_misc_pourover()
    chapters.append(("misc-pourover", "Other Pourover", content, rc))

    # 14. Other Methods (French Press, Cold Brew, etc.)
    content, rc = collect_other_methods()
    chapters.append(("other-methods", "Other Methods", content, rc))

    return chapters


# ---------------------------------------------------------------------------
# EPUB assembly
# ---------------------------------------------------------------------------

def build_epub():
    book = epub.EpubBook()

    # Metadata
    book.set_identifier("coffee-recipes-knowledge-base")
    book.set_title("Coffee Recipes")
    book.set_language("en")
    book.add_author("BrianCuan")
    book.add_author("Lance Hedrick")
    book.add_author("James Hoffmann")

    # Build chapters
    chapter_data = build_chapters()

    total_recipes = sum(rc for _, _, _, rc in chapter_data)

    # Introduction chapter
    intro_md = f"""# Coffee Recipes

A knowledge base of **{total_recipes}** coffee recipes extracted from three YouTube channels:

- **BrianCuan** (114 recipes) — Maximizer. Upgrades every device, explores every profile variant. Turbo shots and high-extraction techniques are his signature.
- **Lance Hedrick** (79 recipes) — Systematizer. Distills techniques into named eigenrecipes with clear parameters. SOUP espresso and low-temp turbo are novel contributions.
- **James Hoffmann** (49 recipes) — Evaluator. Reviews equipment honestly, provides accessible techniques. Creative espresso drinks and detailed puck prep.

## How This Book Is Organized

Each chapter covers one **brewing method**. Recipes from all three youtubers are merged together.

Each chapter starts with **eigenrecipes** — distilled canonical recipes that represent the consensus technique for that brewer. These are the most useful starting points. Individual recipes follow as reference material with full video-specific notes.

Two layers of eigenrecipes:

1. **Cross-youtuber eigenrecipes** — consensus patterns comparing approaches across all three sources
2. **Per-youtuber eigenrecipes** — synthesized from each youtuber's individual recipes for that brewer

## Table of Contents

| Chapter | Recipes |
|---------|---------|
"""
    for _, title, _, rc in chapter_data:
        intro_md += f"| {title} | {rc} |\n"
    intro_md += f"| **Total** | **{total_recipes}** |\n"

    intro_ch = make_chapter(book, "introduction", "Introduction", intro_md, 0)

    # Content chapters
    epub_chapters = [intro_ch]
    for i, (ch_id, title, content, _) in enumerate(chapter_data, 1):
        ch = make_chapter(book, ch_id, title, content, i)
        epub_chapters.append(ch)

    # Table of contents
    book.toc = epub_chapters

    # Spine
    book.spine = ["nav"] + epub_chapters

    # Navigation
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    # Minimal CSS
    style = epub.EpubItem(
        uid="style",
        file_name="style/default.css",
        media_type="text/css",
        content=b"""
body { font-family: Georgia, serif; line-height: 1.6; margin: 1em; }
h1 { font-size: 1.6em; margin-top: 1.5em; }
h2 { font-size: 1.3em; margin-top: 1.2em; }
h3 { font-size: 1.1em; margin-top: 1em; }
table { border-collapse: collapse; width: 100%; margin: 0.8em 0; }
th, td { border: 1px solid #ccc; padding: 0.4em 0.6em; text-align: left; }
th { background: #f5f5f5; }
blockquote { margin: 0.8em 0; padding: 0.4em 1em; border-left: 3px solid #ccc; }
code { background: #f0f0f0; padding: 0.1em 0.3em; font-size: 0.9em; }
hr { border: none; border-top: 1px solid #ddd; margin: 1.5em 0; }
a { color: #1a5276; }
""",
    )
    book.add_item(style)
    for ch in epub_chapters:
        ch.add_item(style)

    # Write
    out = Path(__file__).parent / "coffee-recipes.epub"
    epub.write_epub(str(out), book)
    print(f"Generated {out} ({total_recipes} recipes, {len(epub_chapters)} chapters)")


if __name__ == "__main__":
    build_epub()
