import argparse, json, os, re, shutil
from collections import defaultdict

basedir = os.path.dirname(os.path.abspath(__file__))

# ── Youtuber configs ──────────────────────────────────────────────────────────
# Each youtuber defines: display_name, json_files (category → batch list),
# force_own_file, has_eigenrecipes, and optional category_splits.
#
# category_splits: dict of brewer_name → {classify_fn, cluster_order, cluster_filenames}
#   - classify_fn(recipe) → cluster name
#   - cluster_order: list of cluster names in output order
#   - cluster_filenames: dict of cluster → filename (clusters not listed go to 'misc.md')
#   - merge_into_misc: list of clusters that get merged into misc.md rather than their own file
#
# misc_split: dict with espresso_tags, lever_keywords, portable_keywords → controls
#   how leftover recipes are bucketed into espresso/lever/portable/machine/pourover

def _classify_v60(r):
    tags = set(r.get('tags', []))
    brewer = r.get('brewer', '').lower()
    is_melodrip = 'melodrip' in tags or 'melodrip' in brewer
    if 'iced' in tags:
        return 'Iced'
    if 'high-agitation' in tags:
        return 'High Agitation'
    if 'low-agitation' in tags or is_melodrip:
        return 'Low Agitation'
    return 'Standard'

YOUTUBERS = {
    'briancuan': {
        'display_name': 'BrianCuan',
        'json_files': {
            'espresso': ['espresso-a', 'espresso-b', 'espresso-c1', 'espresso-c2'],
            'v60': ['v60-a', 'v60-b1', 'v60-b2', 'v60-c'],
            'other-pourover': ['other-pourover-a', 'other-pourover-b', 'other-pourover-c', 'other-pourover-d1', 'other-pourover-d2'],
            'small': ['small-a', 'small-b'],
        },
        'force_own_file': {'Hario Switch', 'Cafec Deep 27', 'V60 Mugen', 'AeroPress', 'Decent DE1'},
        'has_eigenrecipes': {'V60', 'Hario Switch', 'AeroPress', 'V60 Mugen', 'April Brewer', 'Orea', 'UFO Dripper', 'Decent DE1'},
        'category_splits': {
            'V60': {
                'classify_fn': _classify_v60,
                'cluster_order': ['High Agitation', 'Low Agitation', 'Standard', 'Iced'],
                'cluster_filenames': {
                    'High Agitation': 'high-agitation.md',
                    'Low Agitation': 'low-agitation.md',
                },
                'merge_into_misc': ['Standard', 'Iced'],
            },
        },
        'misc_split': {
            'espresso_tags': {'espresso', 'lever', 'manual', 'turbo', 'blooming'},
            'lever_keywords': ['pavoni', 'londinium', 'cremina', 'cafelat', 'flair'],
            'portable_keywords': ['picopresso', 'staresso', 'mypressi', 'nomad', 'oxo'],
        },
    },
    'lancehedrick': {
        'display_name': 'Lance Hedrick',
        'json_files': {
            'all': [f'batch-{i:02d}' for i in range(1, 15)],
        },
        'force_own_file': {'AeroPress', 'Hario Switch', 'Clever Dripper', 'Espresso Machine (generic)'},
        'has_eigenrecipes': {'V60', 'OXO Rapid Brewer', 'AeroPress', 'Hario Switch', 'Espresso Machine (generic)'},
        'category_splits': {},
        'misc_split': {
            'espresso_tags': {'espresso', 'lever', 'manual', 'turbo', 'blooming', 'sprover'},
            'lever_keywords': ['pavoni', 'londinium', 'cremina', 'cafelat', 'flair', 'robot', 'strietman'],
            'portable_keywords': ['picopresso', 'staresso', 'mypressi', 'nomad', 'neo'],
        },
    },
    'jameshoffmann': {
        'display_name': 'James Hoffmann',
        'json_files': {
            'all': [f'batch-{i:02d}' for i in range(1, 15)],
        },
        'force_own_file': {'AeroPress', 'Hario Switch', 'French Press', 'Moka Pot', 'Espresso Machine (generic)'},
        'has_eigenrecipes': {'V60', 'AeroPress', 'Espresso Machine (generic)', 'Moka Pot'},
        'category_splits': {},
        'misc_split': {
            'espresso_tags': {'espresso', 'lever', 'manual', 'turbo', 'blooming'},
            'lever_keywords': ['pavoni', 'londinium', 'cremina', 'cafelat', 'flair', 'robot', 'monument', 'rok'],
            'portable_keywords': ['picopresso', 'staresso', 'mypressi', 'nomad', 'cafflano', 'coffee jack', '9barista'],
        },
    },
}

# ── Shared helpers ────────────────────────────────────────────────────────────

def normalize_brewer(b, tags=None):
    if not b:
        return 'Other'
    bl = b.lower()
    tags = tags or []
    is_v60 = 'v60' in bl or bl == 'xbloom' or 'crystal eye' in bl
    if 'switch' in bl:
        return 'Hario Switch'
    if 'mugen' in bl:
        return 'V60 Mugen'
    if 'v60' in bl and 'ufo' in bl:
        return 'V60'
    if is_v60:
        return 'V60'
    if 'orea' in bl or bl == 'ora 01':
        return 'Orea'
    if 'decent' in bl:
        return 'Decent DE1'
    if 'mavam' in bl:
        return 'Mavam Mach Two'
    if 'flair' in bl:
        return 'Flair 58'
    if 'picopresso' in bl:
        return 'Picopresso'
    if 'staresso' in bl:
        return 'Staresso Mini'
    if 'nomad' in bl:
        return 'Uniterra Nomad'
    if 'pavoni' in bl and 'olympia' not in bl:
        return 'La Pavoni Europiccola'
    if 'olympia' in bl or 'cremina' in bl:
        return 'Olympia Cremina / La Pavoni'
    if 'espresso machine' in bl:
        return 'Espresso Machine (generic)'
    if 'gaggia' in bl or 'gaggiuino' in bl:
        return 'Gaggia Classic Pro (Gaggiuino)'
    if 'cafelat' in bl:
        return 'Cafelat Robot'
    if 'londinium' in bl:
        return 'Londinium R24'
    if 'mypressi' in bl:
        return 'Mypressi Twist'
    if 'ufo' in bl:
        return 'UFO Dripper'
    if 'april' in bl:
        return 'April Brewer'
    if 's works' in bl:
        return 'S Works Dripper'
    if 'melodrip column' in bl:
        return 'Melodrip Column'
    if 'aeropress' in bl or 'aero press' in bl:
        return 'AeroPress'
    if 'deep 27' in bl or 'deep27' in bl:
        return 'Cafec Deep 27'
    if 'french press' in bl:
        return 'French Press'
    if 'clever' in bl:
        return 'Clever Dripper'
    if 'chemex' in bl:
        return 'Chemex'
    if 'tricolate' in bl:
        return 'Tricolate'
    if 'moka' in bl or 'neapolitan' in bl or 'kokekaffe' in bl:
        return 'Moka Pot'
    if 'kono' in bl:
        return 'Kono Dripper'
    if 'delter' in bl:
        return 'Delter Press'
    if 'monument' in bl:
        return 'Monument Lever'
    if 'rok' in bl and len(bl) < 10:
        return 'ROK GC'
    if '9barista' in bl:
        return '9Barista'
    if 'oxo' in bl or 'rapid brewer' in bl:
        return 'OXO Rapid Brewer'
    if 'profitec' in bl or 'strietman' in bl or ('espresso' in bl and 'machine' not in bl and len(bl) > 20):
        return 'Espresso Machine (generic)'
    if 'espresso' in bl:
        return 'Espresso Machine (generic)'
    if 'cupping' in bl:
        return 'Cupping'
    return b


def brewer_to_filename(name):
    s = name.lower()
    s = re.sub(r'[^a-z0-9]+', '-', s)
    s = s.strip('-')
    return s


def render_recipe(r):
    lines = []
    lines.append(f"### {r['video_title']}")
    lines.append(f"[Watch on YouTube](https://youtube.com/watch?v={r['video_id']})")
    lines.append('')
    tags = r.get('tags', [])
    if tags:
        lines.append("**Tags:** " + ', '.join(f'`{t}`' for t in tags))
        lines.append('')
    lines.append('| Parameter | Value |')
    lines.append('|-----------|-------|')
    for name, key in [('Brewer','brewer'),('Dose','dose'),('Yield','yield'),('Ratio','ratio'),('Grind','grind'),('Temp','temp'),('Time','time'),('Pours','pours')]:
        val = r.get(key)
        if val is not None and str(val) != 'null' and str(val) != '':
            lines.append(f'| {name} | {str(val).replace("|","\\|")} |')
    lines.append('')
    if r.get('notes'):
        lines.append(f"> **Notes:** {r['notes']}")
    lines.append('')
    return '\n'.join(lines)


# ── Per-youtuber generation ───────────────────────────────────────────────────

def load_recipes(slug, cfg):
    jsondir = os.path.join(basedir, 'extracted_json', slug)
    recipes = []
    for cat, flist in cfg['json_files'].items():
        for f in flist:
            path = os.path.join(jsondir, f'{f}.json')
            with open(path) as fh:
                recipes.extend(json.load(fh))
    return recipes


def generate_youtuber(slug, cfg):
    all_recipes = load_recipes(slug, cfg)
    display = cfg['display_name']
    force_own_file = cfg.get('force_own_file', set())
    has_eigenrecipes = cfg.get('has_eigenrecipes', set())
    category_splits = cfg.get('category_splits', {})
    misc_cfg = cfg.get('misc_split', {})

    # Group by normalized brewer
    by_brewer = defaultdict(list)
    for r in all_recipes:
        nb = normalize_brewer(r.get('brewer', 'Other'), r.get('tags', []))
        by_brewer[nb].append(r)

    # Separate into real files (>=5 recipes or force-listed) and misc
    real_brewers = {}
    misc_recipes = []
    for b, recipes in by_brewer.items():
        if len(recipes) >= 5 or b in force_own_file:
            real_brewers[b] = recipes
        else:
            misc_recipes.extend(recipes)

    sorted_brewers = sorted(real_brewers.keys(), key=lambda x: x.lower())

    outdir = os.path.join(basedir, 'recipies', slug)

    # Back up eigenrecipes before cleaning
    eigenrecipes_backup = {}
    if os.path.isdir(outdir):
        for f in os.listdir(outdir):
            fpath = os.path.join(outdir, f)
            if os.path.isdir(fpath):
                eigen_path = os.path.join(fpath, 'eigenrecipes.md')
                if os.path.exists(eigen_path):
                    with open(eigen_path) as ef:
                        eigenrecipes_backup[f] = ef.read()

    # Clean youtuber output dir
    if os.path.isdir(outdir):
        for f in os.listdir(outdir):
            fpath = os.path.join(outdir, f)
            if f.endswith('.md') and os.path.isfile(fpath):
                os.remove(fpath)
            elif os.path.isdir(fpath):
                shutil.rmtree(fpath)
    else:
        os.makedirs(outdir, exist_ok=True)

    # Write per-brewer output
    for b in sorted_brewers:
        recipes = real_brewers[b]
        dirname = brewer_to_filename(b)
        use_dir = b in has_eigenrecipes
        has_split = b in category_splits

        if has_split:
            split = category_splits[b]
            classify_fn = split['classify_fn']
            cluster_order = split['cluster_order']
            cluster_filenames = split.get('cluster_filenames', {})
            merge_into_misc = set(split.get('merge_into_misc', []))

            bdir = os.path.join(outdir, dirname)
            os.makedirs(bdir, exist_ok=True)
            if dirname in eigenrecipes_backup:
                with open(os.path.join(bdir, 'eigenrecipes.md'), 'w') as f:
                    f.write(eigenrecipes_backup[dirname])

            clusters = defaultdict(list)
            for r in recipes:
                clusters[classify_fn(r)].append(r)

            misc_written = False
            for cluster in cluster_order:
                if cluster not in clusters:
                    continue
                cr = clusters[cluster]
                if cluster in cluster_filenames:
                    cfname = cluster_filenames[cluster]
                elif cluster in merge_into_misc:
                    if misc_written:
                        continue
                    cfname = 'misc.md'
                    cr = []
                    for mc in merge_into_misc:
                        cr.extend(clusters.get(mc, []))
                    misc_written = True
                else:
                    cfname = brewer_to_filename(cluster) + '.md'

                cfpath = os.path.join(bdir, cfname)
                if cfname == 'misc.md':
                    header = f'# {b} - Other ({len(cr)} recipes)'
                else:
                    header = f'# {b} - {cluster} ({len(cr)} recipes)'
                cout = [header, '']
                for r in cr:
                    cout.append(render_recipe(r))
                with open(cfpath, 'w') as cf:
                    cf.write('\n'.join(cout))

        elif use_dir:
            bdir = os.path.join(outdir, dirname)
            os.makedirs(bdir, exist_ok=True)
            if dirname in eigenrecipes_backup:
                with open(os.path.join(bdir, 'eigenrecipes.md'), 'w') as f:
                    f.write(eigenrecipes_backup[dirname])
            out = [f'# {b} ({len(recipes)} recipes)', '']
            for r in recipes:
                out.append(render_recipe(r))
            with open(os.path.join(bdir, 'recipes.md'), 'w') as f:
                f.write('\n'.join(out))

        else:
            fname = dirname + '.md'
            out = [f'# {b} ({len(recipes)} recipes)', '']
            for r in recipes:
                out.append(render_recipe(r))
            with open(os.path.join(outdir, fname), 'w') as f:
                f.write('\n'.join(out))

    # Split misc into subcategories
    espresso_tags = misc_cfg.get('espresso_tags', set())
    lever_keywords = misc_cfg.get('lever_keywords', [])
    portable_keywords = misc_cfg.get('portable_keywords', [])

    misc_lever = []
    misc_portable = []
    misc_machine = []
    misc_pourover = []

    for r in misc_recipes:
        tags = set(r.get('tags', []))
        bl = (r.get('brewer', '') or '').lower()
        if tags & espresso_tags:
            if any(k in bl for k in lever_keywords):
                misc_lever.append(r)
            elif any(k in bl for k in portable_keywords):
                misc_portable.append(r)
            else:
                misc_machine.append(r)
        else:
            misc_pourover.append(r)

    # Write espresso subdirectory
    espresso_subdir = os.path.join(outdir, 'espresso')
    os.makedirs(espresso_subdir, exist_ok=True)
    if 'espresso' in eigenrecipes_backup:
        with open(os.path.join(espresso_subdir, 'eigenrecipes.md'), 'w') as f:
            f.write(eigenrecipes_backup['espresso'])

    espresso_sections = [
        ('Lever Espresso', misc_lever, 'lever.md'),
        ('Portable Espresso', misc_portable, 'portable.md'),
        ('Machine Espresso', misc_machine, 'machine.md'),
    ]
    for label, recipes, fname in espresso_sections:
        if recipes:
            fpath = os.path.join(espresso_subdir, fname)
            out = [f'# {label} ({len(recipes)} recipes)', '']
            for r in recipes:
                out.append(render_recipe(r))
            with open(fpath, 'w') as f:
                f.write('\n'.join(out))

    # Write misc-pourover flat
    if misc_pourover:
        fpath = os.path.join(outdir, 'misc-pourover.md')
        out = [f'# Misc Pourover ({len(misc_pourover)} recipes)', '']
        for r in misc_pourover:
            out.append(render_recipe(r))
        with open(fpath, 'w') as f:
            f.write('\n'.join(out))

    # Write per-youtuber recipes.md index
    espresso_total = len(misc_lever) + len(misc_portable) + len(misc_machine)
    total = sum(len(v) for v in real_brewers.values()) + len(misc_recipes)
    out = [f'# {display} Coffee Recipes', '']
    out.append(f'*{total} recipes extracted from {display} YouTube transcripts*')
    out.append('')
    out.append('## Brewers')
    out.append('')
    for b in sorted_brewers:
        count = len(real_brewers[b])
        dirname = brewer_to_filename(b)
        if b in has_eigenrecipes:
            out.append(f'- [{b} ({count})]({dirname}/eigenrecipes.md)')
        else:
            out.append(f'- [{b} ({count})]({dirname}.md)')
    if espresso_total:
        espresso_eigen = os.path.exists(os.path.join(outdir, 'espresso', 'eigenrecipes.md'))
        if espresso_eigen:
            out.append(f'- [Espresso ({espresso_total})](espresso/eigenrecipes.md)')
        else:
            out.append(f'- [Espresso ({espresso_total})](espresso/lever.md)')
    if misc_pourover:
        out.append(f'- [Misc Pourover ({len(misc_pourover)})](misc-pourover.md)')
    out.append('')
    with open(os.path.join(outdir, 'recipes.md'), 'w') as f:
        f.write('\n'.join(out))

    print(f'{display}: {total} recipes')
    for b in sorted_brewers:
        dirname = brewer_to_filename(b)
        if b in has_eigenrecipes:
            print(f'  {len(real_brewers[b]):3d}  {dirname}/')
        else:
            print(f'  {len(real_brewers[b]):3d}  {dirname}.md')
    for label, recipes, fname in espresso_sections:
        if recipes:
            print(f'  {len(recipes):3d}  espresso/{fname}')
    if misc_pourover:
        print(f'  {len(misc_pourover):3d}  misc-pourover.md')

    return total


# ── Top-level index ───────────────────────────────────────────────────────────

def generate_top_level_index(generated):
    """Write recipies/recipes.md linking to each youtuber's index."""
    out = ['# Coffee Recipes', '']
    for slug, (display, total) in sorted(generated.items()):
        out.append(f'- [{display} ({total} recipes)]({slug}/recipes.md)')
    out.append('')
    # Cross-youtuber eigenrecipes
    eigendir = os.path.join(basedir, 'recipies', 'eigenrecipes')
    if os.path.isdir(eigendir):
        files = sorted(f for f in os.listdir(eigendir) if f.endswith('.md'))
        if files:
            out.append('## Cross-Youtuber Eigenrecipes')
            out.append('')
            for f in files:
                name = f.replace('.md', '').replace('-', ' ').title()
                out.append(f'- [{name}](eigenrecipes/{f})')
            out.append('')
    outpath = os.path.join(basedir, 'recipies', 'recipes.md')
    with open(outpath, 'w') as f:
        f.write('\n'.join(out))


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='Generate recipe markdown from extracted JSON')
    parser.add_argument('--youtuber', help='Generate for a single youtuber (slug)')
    args = parser.parse_args()

    if args.youtuber:
        if args.youtuber not in YOUTUBERS:
            parser.error(f'Unknown youtuber: {args.youtuber}. Available: {", ".join(YOUTUBERS)}')
        slugs = [args.youtuber]
    else:
        slugs = list(YOUTUBERS.keys())

    generated = {}
    for slug in slugs:
        cfg = YOUTUBERS[slug]
        total = generate_youtuber(slug, cfg)
        generated[slug] = (cfg['display_name'], total)

    generate_top_level_index(generated)
    print(f'\nDone. Top-level index: recipies/recipes.md')


if __name__ == '__main__':
    main()
