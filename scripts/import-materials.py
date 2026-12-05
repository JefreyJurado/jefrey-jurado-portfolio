"""Imports the case-study folders from Graphic-Design-Portfolio-Materials into the site.

Reads the source folder (never writes to it), saves a resized master of every image in
src/assets/work/<slug>/ (Astro then makes the AVIF/WebP sizes at build time) and writes one
src/content/projects/<slug>.json per case study.

Usage: python scripts/import-materials.py <path to Graphic-Design-Portfolio-Materials>
Re-running overwrites the generated folders and files.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

SRC = Path(sys.argv[1])
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'src/assets/work'
CONTENT = ROOT / 'src/content/projects'
MAX_EDGE = 2400  # Enough for the zoom view; Astro makes the smaller sizes.

# slug, folder(s), page-level fields. Folders are relative to SRC.
NOOR = {'year': '2021 – 2024'}  # client comes from each folder's brandName
CASES = [
    ('nenas-herald-coffee', [f'Packaging-Design/Herbal Coffee/{s}' for s in
                             ['Herbal-Coffee', 'Collagen-Coffee', 'Inday-Coffee', 'Insulin-Coffee', 'Purple-Coffee', 'Tindog-Coffee']],
     {'title': "Nena's Herald Coffee Line", 'client': "Nena's-Herald Health & Beauty Products", 'year': '2022 – 2024',
      'featured': True, 'order': 1,
      'summary': 'Six 21g herbal coffee sachets: Amazon A+ modules, flat print die-lines and one shared pack system.'}),
    ('tofu-garlic-malunggay', ['Packaging-Design/Tofu-Garlic'], {**NOOR, 'featured': True, 'order': 2}),
    ('blue-ternate-roselle-tea', ['Packaging-Design/Tea'], {**NOOR, 'featured': True, 'order': 3}),
    ('banana-thins', ['Packaging-Design/Banana-Thins'], {'featured': True, 'order': 4}),
    ('honest-farm-chicken', ['Packaging-Design/Chicken'], {'order': 10}),
    ('peanut-butter', ['Packaging-Design/Peanut-Butter'], {**NOOR, 'order': 11}),
    ('bignay-jam', ['Packaging-Design/Bignay-Jam'], {**NOOR, 'order': 12}),
    ('calamansi-juice', ['Packaging-Design/Calamansi-Juice'], {**NOOR, 'order': 13}),
    ('chili-garlic-paste', ['Packaging-Design/Chili-Garlic-Paste'], {'order': 14}),
    ('chili-powder', ['Packaging-Design/Chilli-Powder'], {**NOOR, 'order': 15}),
    ('paprika-powder', ['Packaging-Design/Paprika-Powder'], {**NOOR, 'order': 16}),
    ('frizzled-mushroom', ['Packaging-Design/Frizzled-Mushroom'], {**NOOR, 'order': 17}),
    ('coffee-with-moringa', ['Packaging-Design/Coffee-with-Moringa'], {**NOOR, 'order': 18}),
    ('rice-coffee-with-moringa', ['Packaging-Design/Rice-Coffee-with-Moringa'], {**NOOR, 'order': 19}),
    ('turmeric-ginger-tea', ['Packaging-Design/Turmeric'], {**NOOR, 'order': 20}),
    ('brown-cane-sugar', ['Packaging-Design/Sugar-Cane'], {**NOOR, 'order': 21}),
    ('smith-brochure', ['Brochure'], {'group': 'print', 'category': 'Brochure', 'year': '2019 – 2021',
                                      'client': 'Secular Male Institute of the Two Hearts of Jesus and Mary',
                                      'featured': True, 'order': 5}),
    ('wilmark-marivic-wedding', ['Wedding-Invitation/wilmark-marivic-wedding-invitation-aplus'],
     {'group': 'invitations', 'category': 'Wedding Invitation', 'year': '', 'client': 'Private client', 'featured': True, 'order': 6}),
    ('roana-debut', ['Wedding-Invitation/roana-18-debut-invitation-aplus'],
     {'group': 'invitations', 'category': 'Debut Invitation', 'year': '', 'client': 'Private client', 'order': 30}),
]

SOCIAL_SETS = {
    **{i: ('SHInsures — insurance quote posts', 'SHInsures / insurance advisor') for i in range(1, 6)},
    6: ('LifePeaks Heaven — AXA hiring campaign', 'LifePeaks Heaven · AXA Philippines advisor team'),
    **{i: ('SMITH — liturgical feast days', 'Secular Male Institute of the Two Hearts of Jesus and Mary') for i in range(7, 10)},
}


def case_dir(folder: Path) -> Path:
    """The folder holding project-data.json (a case folder sits one level down)."""
    return folder if (folder / 'project-data.json').exists() else next(folder.glob('*/project-data.json')).parent


def save_master(src: Path, dest: Path) -> None:
    im = Image.open(src)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        bg = Image.new('RGB', im.size, 'white')
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert('RGB')
    im.thumbnail((MAX_EDGE, MAX_EDGE), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, 'JPEG', quality=85, optimize=True, progressive=True)  # no EXIF carried over


def alts_from_html(path: Path) -> dict:
    text = path.read_text(encoding='utf-8')
    return {m[0]: html.unescape(m[1]) for m in re.findall(r'<img src="\./assets/([^"]+)" alt="([^"]*)"', text)}


def import_product(slug: str, folder: Path) -> dict:
    d = case_dir(folder)
    data = json.loads((d / 'project-data.json').read_text(encoding='utf-8'))
    alts = alts_from_html(d / 'index.html')
    modules = []
    for a in data['assets']:
        name = Path(a['file']).name
        out = Path(name).with_suffix('.jpg').name
        save_master(d / a['file'], ASSETS / slug / out)
        modules.append({
            'image': f'/src/assets/work/{slug}/{out}',
            'title': a['title'],
            'subtitle': a['subtitle'],
            'role': a['role'],
            'dimensions': a['dimensions'],
            'stack': bool(a['inAPlusStack']),
            'craft': a['craftRole'] or '',
            'pitch': a['clientPitch'],
            'alt': alts.get(name) or f"{data['productName']} — {a['title']}",
        })
    return {
        'name': data['productName'],
        'format': data['packageFormat'],
        'highlights': data['highlights'],
        'specs': data['specs'],
        'modules': modules,
        '_brand': data['brandName'],
    }


def write(slug: str, entry: dict) -> None:
    (CONTENT / f'{slug}.json').write_text(json.dumps(entry, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def main() -> None:
    for p in list(ASSETS.iterdir()) if ASSETS.exists() else []:
        shutil.rmtree(p)
    for p in CONTENT.glob('*.json'):
        p.unlink()
    CONTENT.mkdir(parents=True, exist_ok=True)

    for slug, folders, page in CASES:
        products = [import_product(slug, SRC / f) for f in folders]
        first = products[0]
        brand = first.pop('_brand')
        for p in products[1:]:
            p.pop('_brand')
        hl = first['highlights'][0].rstrip('.')
        write(slug, {
            'title': page.get('title', first['name']),
            'group': page.get('group', 'packaging'),
            'featured': page.get('featured', False),
            'order': page.get('order', 100),
            # One spelling for the Noor's range (the source folders spell it three ways).
            'client': page.get('client', "Noor's Gourmet Food" if brand.lower().startswith('noor') else brand),
            'category': page.get('category', 'Packaging · Amazon A+'),
            'year': page.get('year', ''),
            'summary': page.get('summary', f'{hl}.'),
            'products': products,
        })

    # Social media: no instruction files, so each numbered folder becomes one set.
    sets = []
    for i in range(1, 10):
        folder = SRC / 'Social-Media-Post' / str(i)
        name, client = SOCIAL_SETS[i]
        files = sorted(folder.glob('*.jpg'), key=lambda f: (not f.stem.startswith('S'), f.stem))
        modules = []
        for f in files:
            out = f'set-{i}-{f.stem.lower().replace("_", "-")}.jpg'
            save_master(f, ASSETS / 'social-media-posts' / out)
            mock = f.stem == f'S{i}'
            label = f.stem.replace('SMITH_', '').replace('Feasts_', '').replace('_', ' ')
            modules.append({
                'image': f'/src/assets/work/social-media-posts/{out}',
                'title': 'Facebook, Instagram and X preview' if mock else label,
                'subtitle': 'Platform mockup' if mock else 'Feed post',
                'role': '', 'dimensions': '', 'stack': False,
                'craft': 'composite' if mock else '',
                'pitch': '',
                'alt': (f'{name}: three phones showing the posts on Facebook, Instagram and X' if mock
                        else f'{name}: {label} social media post'),
            })
        sets.append({'name': name, 'format': client, 'highlights': [], 'specs': [], 'modules': modules})
    write('social-media-posts', {
        'title': 'Social Media Posts', 'group': 'social', 'featured': False, 'order': 40,
        'client': 'SHInsures, LifePeaks Heaven (AXA) and SMITH', 'category': 'Social Media', 'year': '2019 – 2024',
        'summary': 'Nine post sets for an insurance advisor, an AXA hiring drive and a Catholic institute, shown in the feed.',
        'products': sets,
    })


if __name__ == '__main__':
    main()
