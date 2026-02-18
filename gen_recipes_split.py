import json, os, re, shutil
from collections import defaultdict

# Load all rewrite files
files = {
    'espresso': ['espresso-a', 'espresso-b', 'espresso-c1', 'espresso-c2'],
    'v60': ['v60-a', 'v60-b1', 'v60-b2', 'v60-c'],
    'other-pourover': ['other-pourover-a', 'other-pourover-b', 'other-pourover-c', 'other-pourover-d1', 'other-pourover-d2'],
    'small': ['small-a', 'small-b']
}

basedir = os.path.dirname(os.path.abspath(__file__))
jsondir = os.path.join(basedir, 'extracted_json')

all_recipes = []
for cat, flist in files.items():
    for f in flist:
        path = os.path.join(jsondir, f'brianquan-rewrite-{f}.json')
        with open(path) as fh:
            data = json.load(fh)
            all_recipes.extend(data)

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
    if 'aeropress' in bl:
        return 'AeroPress'
    if 'deep 27' in bl or 'deep27' in bl:
        return 'Cafec Deep 27'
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

# Group by normalized brewer
by_brewer = defaultdict(list)
for r in all_recipes:
    nb = normalize_brewer(r.get('brewer', 'Other'), r.get('tags', []))
    by_brewer[nb].append(r)

# Separate into real files (>=5 recipes or force-listed) and misc
force_own_file = {'Hario Switch', 'Cafec Deep 27', 'V60 Mugen', 'AeroPress'}
real_brewers = {}
misc_recipes = []
for b, recipes in by_brewer.items():
    if len(recipes) >= 5 or b in force_own_file:
        real_brewers[b] = recipes
    else:
        misc_recipes.extend(recipes)

sorted_brewers = sorted(real_brewers.keys(), key=lambda x: x.lower())

outdir = os.path.join(basedir, 'recipies')

# Brewers that get directories (have eigenrecipes or multiple category files)
has_eigenrecipes = {'V60', 'Hario Switch', 'AeroPress', 'V60 Mugen', 'April Brewer', 'Orea'}

# Back up eigenrecipes before cleaning
eigenrecipes_backup = {}
for f in os.listdir(outdir):
    fpath = os.path.join(outdir, f)
    if os.path.isdir(fpath):
        eigen_path = os.path.join(fpath, 'eigenrecipes.md')
        if os.path.exists(eigen_path):
            with open(eigen_path) as ef:
                eigenrecipes_backup[f] = ef.read()

# Clean everything
for f in os.listdir(outdir):
    fpath = os.path.join(outdir, f)
    if f.endswith('.md') and os.path.isfile(fpath):
        os.remove(fpath)
    elif os.path.isdir(fpath):
        shutil.rmtree(fpath)

def classify_v60(r):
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

V60_CLUSTER_ORDER = ['High Agitation', 'Low Agitation', 'Standard', 'Iced']

# Write per-brewer output
for b in sorted_brewers:
    recipes = real_brewers[b]
    dirname = brewer_to_filename(b)
    use_dir = b in has_eigenrecipes or b == 'V60'

    if b == 'V60':
        # V60: directory with eigenrecipes + category files
        bdir = os.path.join(outdir, dirname)
        os.makedirs(bdir, exist_ok=True)
        if dirname in eigenrecipes_backup:
            with open(os.path.join(bdir, 'eigenrecipes.md'), 'w') as f:
                f.write(eigenrecipes_backup[dirname])
        clusters = defaultdict(list)
        for r in recipes:
            clusters[classify_v60(r)].append(r)
        for cluster in V60_CLUSTER_ORDER:
            if cluster not in clusters:
                continue
            cr = clusters[cluster]
            if cluster in ('High Agitation', 'Low Agitation'):
                cfname = brewer_to_filename(cluster) + '.md'
            else:
                cfname = 'misc.md'
                if cluster == 'Standard':
                    cr = clusters.get('Standard', []) + clusters.get('Iced', [])
                elif cluster == 'Iced':
                    continue
            cfpath = os.path.join(bdir, cfname)
            header = f'# {b} - {cluster} ({len(cr)} recipes)' if cfname != 'misc.md' else f'# {b} - Other ({len(cr)} recipes)'
            cout = [header, '']
            for r in cr:
                cout.append(render_recipe(r))
            with open(cfpath, 'w') as cf:
                cf.write('\n'.join(cout))

    elif use_dir:
        # Directory with eigenrecipes + recipes.md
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
        # Flat file
        fname = dirname + '.md'
        out = [f'# {b} ({len(recipes)} recipes)', '']
        for r in recipes:
            out.append(render_recipe(r))
        with open(os.path.join(outdir, fname), 'w') as f:
            f.write('\n'.join(out))

# Split misc into subcategories
espresso_tags = {'espresso', 'lever', 'manual', 'turbo', 'blooming'}
lever_keywords = ['pavoni', 'londinium', 'cremina', 'cafelat', 'flair']
portable_keywords = ['picopresso', 'staresso', 'mypressi', 'nomad', 'oxo']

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

# Write recipes.md index
espresso_total = len(misc_lever) + len(misc_portable) + len(misc_machine)
total = sum(len(v) for v in real_brewers.values()) + len(misc_recipes)
out = ['# BrianQuan Coffee Recipes', '']
out.append(f'*{total} recipes extracted from BrianQuan YouTube transcripts*')
out.append('')
out.append('## Brewers')
out.append('')
for b in sorted_brewers:
    count = len(real_brewers[b])
    dirname = brewer_to_filename(b)
    if b in has_eigenrecipes or b == 'V60':
        out.append(f'- [{b} ({count})]({dirname}/eigenrecipes.md)')
    else:
        out.append(f'- [{b} ({count})]({dirname}.md)')
if espresso_total:
    out.append(f'- [Espresso ({espresso_total})](espresso/lever.md)')
if misc_pourover:
    out.append(f'- [Misc Pourover ({len(misc_pourover)})](misc-pourover.md)')
out.append('')
with open(os.path.join(outdir, 'recipes.md'), 'w') as f:
    f.write('\n'.join(out))

print(f'Done: {total} recipes across:')
for b in sorted_brewers:
    dirname = brewer_to_filename(b)
    if b in has_eigenrecipes or b == 'V60':
        print(f'  {len(real_brewers[b]):3d}  {dirname}/')
    else:
        print(f'  {len(real_brewers[b]):3d}  {dirname}.md')
for label, recipes, fname in espresso_sections:
    if recipes:
        print(f'  {len(recipes):3d}  espresso/{fname}')
if misc_pourover:
    print(f'  {len(misc_pourover):3d}  misc-pourover.md')
