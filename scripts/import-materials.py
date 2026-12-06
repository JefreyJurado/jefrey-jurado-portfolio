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

# slug, folder, page-level fields. Folders are relative to SRC. Order follows the Work grid.
NOOR = {'year': '2021 – 2024'}  # client comes from each folder's brandName
HERALD = {'client': "Nena's-Herald Health & Beauty Products", 'year': '2022 – 2024'}
HC = 'Packaging-Design/Herbal Coffee'
BIR_NOTE = 'Design contest entry — not the official BIR logo.'

CASES = [
    ('tofu-garlic-malunggay', 'Packaging-Design/Tofu-Garlic', {**NOOR, 'featured': True}),
    ('blue-ternate-roselle-tea', 'Packaging-Design/Tea', {**NOOR, 'featured': True}),
    ('smith-brochure', 'Brochure', {'group': 'print', 'category': 'Brochure', 'year': '2019 – 2021', 'featured': True,
                                    'client': 'Secular Male Institute of the Two Hearts of Jesus and Mary (SMITH)'}),
    ('banana-thins', 'Packaging-Design/Banana-Thins', {'featured': True}),
    ('nenas-herald-herbal-coffee', f'{HC}/Herbal-Coffee', {**HERALD}),
    ('wilmark-marivic-wedding', 'Wedding-Invitation/wilmark-marivic-wedding-invitation-aplus',
     {'group': 'invitations', 'category': 'Wedding Invitation', 'client': 'Private client', 'featured': True}),
    ('peanut-butter', 'Packaging-Design/Peanut-Butter', NOOR),
    ('honest-farm-chicken', 'Packaging-Design/Chicken', {}),
    ('nenas-herald-collagen-coffee', f'{HC}/Collagen-Coffee', HERALD),
    ('bignay-jam', 'Packaging-Design/Bignay-Jam', NOOR),
    ('calamansi-juice', 'Packaging-Design/Calamansi-Juice', NOOR),
    ('nenas-herald-purple-coffee', f'{HC}/Purple-Coffee', HERALD),
    ('chili-garlic-paste', 'Packaging-Design/Chili-Garlic-Paste', {}),
    ('chili-powder', 'Packaging-Design/Chilli-Powder', NOOR),
    ('nenas-herald-inday-coffee', f'{HC}/Inday-Coffee', HERALD),
    ('paprika-powder', 'Packaging-Design/Paprika-Powder', NOOR),
    ('frizzled-mushroom', 'Packaging-Design/Frizzled-Mushroom', NOOR),
    ('nenas-herald-insulin-coffee', f'{HC}/Insulin-Coffee', HERALD),
    ('coffee-with-moringa', 'Packaging-Design/Coffee-with-Moringa', NOOR),
    ('rice-coffee-with-moringa', 'Packaging-Design/Rice-Coffee-with-Moringa', NOOR),
    ('nenas-herald-tindog-coffee', f'{HC}/Tindog-Coffee', HERALD),
    ('turmeric-ginger-tea', 'Packaging-Design/Turmeric', NOOR),
    ('brown-cane-sugar', 'Packaging-Design/Sugar-Cane', NOOR),
    ('roana-debut', 'Wedding-Invitation/roana-18-debut-invitation-aplus',
     {'group': 'invitations', 'category': 'Debut Invitation', 'client': 'Private client'}),
    # Added 6 Dec 2026 (owner's 8 new folders). Same case layout as above; one filter group each.
    ('southern-tagalog-herald', 'Newspaper-Publication', {'group': 'print', 'category': 'Newspaper', 'seq': True,
      'title': 'The Southern Tagalog Herald: Laguna, Batangas & Cavite Editions',
      'intro': 'Three provincial editions of a weekly broadsheet (Laguna, Batangas and Cavite), four pages each',
      'tail': 'Every page as laid out for press, plus studio photos of each edition.'}),
    ('sofias-rice-sack', 'Sack-Packaging/sofia-s-rice-denorado-25-kg-sack-aplus',
     {'category': 'Sack Packaging', 'client': 'WGomez Vegetables & Grain Trading'}),
    ('wencys-rice-sack', 'Sack-Packaging/wency-s-rice-maharlika-25-kg-sack-aplus',
     {'category': 'Sack Packaging', 'client': 'WGomez Vegetables & Grain Trading'}),
    ('birds-calendar', 'Calendar-Design', {'group': 'print', 'category': 'Calendar', 'client': 'Maratelcoms', 'year': '2022', 'seq': True,
      # Site copy only (owner, 6 Dec 2026); the same typos are printed inside 05-may and 09-september, left as is.
      # The cover photo shows bald eagles, so it is called 'Eagles' (as printed on it), not 'Philippine Eagle'.
      'retitle': [('Twin Bald Eagles', 'Twin Eagles'), ('Bald Eagles', 'Eagles'), ('bald eagle', 'eagle'),
                  ('Green Raquet Tail', 'Green Racket-tail'), ('Philippine Talking Myan', 'Philippine Talking Myna')]}),
    ('logo-design', 'Logo-Design', {'group': 'branding', 'category': 'Logo Design', 'client': '7 clients + 1 contest entry', 'seq': True,
      'title': 'Logo Design (8 Marks)',
      'intro': 'Seven logos for brands in food, cars and education, plus a design contest entry for the BIR',
      'tail': 'Master files for every mark and one styled mockup each.',
      'specs': [{'label': 'Marks', 'value': '7 client logos + 1 design contest entry'},
                {'label': 'Studio Mockups', 'value': '8 Individual Material Scenes (1-to-1)'},
                {'label': 'Deliverable Roles', 'value': 'Monogram, Heraldic Crest, Mascot & Seal'}],
      # Owner OK 6 Dec 2026: the BIR mark was a contest entry (not selected). To take it off the site, add 'omit': ['bir'].
      'notes': {'bir': BIR_NOTE}}),
    ('calling-cards', 'Calling-Card', {'group': 'branding', 'category': 'Business Cards', 'seq': True, 'title': 'Business Cards (4 Brands)',
                                       'client': "Elmer Gravel & Sand · Noor Halal · MC Luxe PhotoBooth · Nena's-Herald"}),
    ('cisco-proxy-statement', 'Sample-Annual-Report',
     {'group': 'print', 'category': 'Annual Report', 'client': 'Sample piece (not commissioned by Cisco)', 'seq': True,
      'title': 'Proxy Statement & Annual Meeting Notice (Cisco, design study)',
      'intro': 'A seven-page proxy statement and annual meeting notice, laid out as a design study in corporate reporting',
      'tail': 'Self-initiated sample; not affiliated with or commissioned by Cisco.'}),
    ('pare-ko-yan-flyer', 'Flyers/pare-ko-yan-ulam-rice-sarap-promo-flyer-aplus', {'group': 'print', 'category': 'Flyer',
      'intro': 'A tall rack-card promo for a ₱69 rice meal, with the full rice-bowl menu on the back',
      'gloss': {'front': 'Ulam Rice Sarap = tasty rice meals'}}),
    ('ordination-stampita', 'Flyers/presbyteral-ordination-stampita-rev-errol-salcedo-cjm-aplus',
     {'group': 'print', 'category': 'Keepsake Card', 'client': 'Private client',
      'intro': 'A 2 × 5 in ordination keepsake card, with the Prayer for Vocation by St. John Eudes on the back'}),
    ('facebook-cover-banners', 'Facebook-Banner',
     {'group': 'social', 'category': 'Facebook Covers', 'seq': True, 'title': 'Facebook Cover Banners (3 Brands)', 'client': 'MCEarly Auto · LifePeaks Heaven · SHInsures',
      'intro': 'Facebook covers for three businesses, with nothing hidden behind the profile photo or cut off on phones',
      'tail': 'The cover graphics, plus laptop mockups of each live page.', 'skip_specs': ['Client Pages']}),
]

# The source folders describe interactive viewers (3D flips, simulators) that the site doesn't have,
# so those lines are left out for every project.
NOT_ON_SITE = re.compile(r'interactive|simulator|3D (front|flip)|flipper|source brief', re.I)

# Social media (no instruction files): 9 folders grouped into 5 campaigns, per Marites' owner-approved addendum.
# posts: folder -> [(file stem, title, full words for the alt text, English gloss or '' , lang)]
SOCIAL = [
    ('shinsures-mindset', 'SHInsures · Mindset quotes', [1, 4],
     'Weekly quote posts that keep an independent life-insurance advisor\'s feed active between product posts.'),
    ('shinsures-why-insure', 'SHInsures · Why life insurance', [2],
     'Three posts that answer "why buy life insurance now?" with one emotional hook each.'),
    ('shinsures-investing', 'SHInsures · Investing basics', [3, 5],
     "Investing ideas explained with everyday images (cookies, Noah's ark, road signs) for first-time investors."),
    ('axa-hiring', 'AXA / LifePeaks Heaven · Recruitment', [6],
     'Hiring posts for unit managers, financial advisors and admin staff, with role details people can read on a phone.'),
    ('smith-liturgical', 'SMITH · Feasts & events', [7, 8, 9],
     "Feast-day graphics and event posts for a religious institute, using the Church calendar's own colours."),
]
MOCKUP_FROM = {4: 5, 5: 4}
SOCIAL_CLIENT = {1: 'SHInsures', 4: 'SHInsures', 2: 'SHInsures', 3: 'SHInsures', 5: 'SHInsures',
                 6: 'LifePeaks Heaven · AXA Philippines', 7: 'Secular Male Institute of the Two Hearts of Jesus and Mary (SMITH)'}
POSTS = {
    1: [('Poster_2', 'Sacrifice for your dream',
         'If di ka willing mag-SAKRIPISYO para sa PANGARAP mo. Magsa-SAKRIPISYO ang PANGARAP mo.',
         "If you won't make sacrifices for your dream, your dream becomes the sacrifice.", 'tl'),
        ('Poster_3', 'People with goals',
         "\u201cPeople with goals succeed because they know where they're going.\u201d Three people smiling over a document.", '', ''),
        ('Poster_4', 'Prepare for the unexpected',
         'Kapag hindi napaghandaan ang problemang hindi inaasahan, baka sumakit lang ang ulo at mauwi sa utangan.',
         "If you don't prepare for problems you didn't see coming, you may end up with a headache, and in debt.", 'tl')],
    4: [('Poster_11', 'Reject rejection', 'Successful people reject rejection. — John C. Maxwell. A smiling graduate in cap and gown.', '', ''),
        ('Poster_7', 'Powerless without your reaction',
         '\u201cDo not get upset with people or situations, both are powerless without your reaction.\u201d', '', ''),
        ('Poster_8', 'Millennials and insurance',
         'Di pa naman talaga kailangan ng MILLENIALS ang Life and Health Insurance.',
         "\u201cMillennials don't really need life and health insurance yet.\u201d (the post quotes this belief)", 'tl')],
    2: [('Poster_7', 'Your kids won\'t go hungry',
         "The purpose of life insurance is simple: if God calls you home today, your kids won't go hungry. A child on his father's shoulders.", '', ''),
        ('Poster_8', 'Ten years too early',
         "Life Insurance: it's cheaper to buy 10 years too early than 1 minute too late. A hand holding an alarm clock.", '', ''),
        ('Poster_9', 'A safety net',
         "You don't buy life insurance because you are going to die, but because those you love are going to live. "
         "In case you can't be there to catch them, make sure you leave a safety net.", '', '')],
    3: [('Poster_10', 'Always plan ahead', '\u201cAlways PLAN AHEAD.\u201d It wasn\'t raining when Noah built the ark. A wooden ark.', '', ''),
        ('Poster_12', 'Investing is like cookies', 'Why investing is like eating cookies? A stack of chocolate chip cookies.', '', ''),
        ('Poster_13', 'The longer the cookie is dipped',
         'The longer the cookie is dipped in milk, the yummier it gets. Based on history, markets really drop during a crisis, '
         'but they recover, and usually the recovery is strong and sustained. This represents a rare opportunity for long term investors.', '', '')],
    5: [('Poster_1', 'Four investment questions',
         'My criteria for investment is four things: What is the project? Who are the partners? What is the financing? Who will manage it?', '', ''),
        ('Poster_3', 'Productive in your 20s and 30s',
         'At 20 or 30 years old dapat PRODUCTIVE ka. Yan kasi ang crucial. Bago mag 40 dapat unti-unti ka nang nagbabawas ng trabaho '
         'para pagdating mo ng 50 to 60 years old, nagrerelax ka na lang.',
         "In your 20s and 30s, be productive; that's the crucial stretch. Before 40, start easing off so that by 50 to 60 you can just relax.", 'tl'),
        ('Poster_5', 'Stay diversified',
         "I'm worried I might lose my investment. What do I do? Stay diversified. Diversifying your investment portfolio means moving your "
         'funds to different investment types. This would help protect your funds during extreme ups and downs of the market.', '', '')],
    6: [('Hiring_Poster_1', 'Unit managers',
         'AXA is hiring unit managers. Benefits: 30–50k monthly compensation, highly paying variable commission, HMO and life insurance '
         'coverage, car loan subsidy, training and career development, travel incentives. Qualifications: passionate and effective leader, '
         'strong background in recruiting and developing people, sales management background preferred. Know You Can.', '', ''),
        ('Hiring_Poster_2', 'Financial advisors',
         "AXA and LifePeaks Heaven: Experience the difference. We're hiring financial advisors. Come and join our team. Know You Can.", '', ''),
        ('Hiring_Poster_3', 'Admin and recruitment',
         "AXA: We're hiring an admin assistant and a recruitment specialist. Experience the difference. A laptop and coffee mug on a desk.", '', '')],
    7: [('All-Saints', 'All Saints',
         'November 1. The Solemnity of All Saints. \u201cTo be a saint is not a privilege of a few… all of us in baptism have the inheritance '
         'of being able to become saints. Sanctity is a vocation for everyone.\u201d — Pope Francis', '', ''),
        ('Ash_Wednesday', 'Ash Wednesday',
         'Ash Wednesday. \u201cAll go to the same place; all come from dust, and to dust all return.\u201d Ecclesiastes 3:20. '
         'A priest in violet vestments holding a bowl of ashes.', '', ''),
        ('SMITH_Feasts_Exaltation_of_the_cross', 'Exaltation of the Holy Cross',
         'Feast of the Exaltation of the Holy Cross, September 14. \u201cFor God did not send his Son into the world to condemn the world, '
         'but that the world might be saved through Him.\u201d John 3:17', '', '')],
    8: [('Laetare_Sunday', 'Laetare Sunday',
         'Laetare Sunday. \u201cRejoice, Jerusalem, and all who love her. Be joyful, all who were in mourning; exult and be satisfied at her '
         'consoling breast.\u201d Isaiah 66:10–11', '', ''),
        ('The_Annunciation', 'The Annunciation',
         'Solemnity of the Annunciation of the Lord. \u201cBehold, I am the handmaid of the Lord. May it be done to me according to your '
         'word.\u201d Luke 1:38', '', ''),
        ('The_Holy_Trinity', 'The Most Holy Trinity',
         'Solemnity of the Most Holy Trinity, over a round stained-glass window. \u201cThe grace of the Lord Jesus Christ, the love of God, '
         'and the communion of the Holy Spirit be with all of you.\u201d 2 Corinthians 13:14', '', '')],
    9: [('Mass_for_the_dead_5x4', 'Novena Masses',
         'Novena Masses for the Faithful Departed (Missa Pro Defunctis), November 2–11, 2022, every 6 pm at Two Hearts Chapel.', '', ''),
        ('SMITH_Vigil_2', 'Reparation vigil',
         'Join us: Communion of Reparation Vigil in honour of the Most Sacred Heart of Jesus and the Immaculate Heart of Mary, '
         '5–6 May 2023, from 8 pm at Two Hearts Chapel. Holy Mass, Rosary, Eucharistic Adoration.', '', ''),
        ('SMITH_Vocation_Updated', 'Vocations and scholarship',
         'SMITH is now accepting vocations, with a scholarship program at Mater Redemptoris Collegium, enrolling for AY 2022–2023: '
         'Bachelor of Arts in Communication, and Bachelor of Arts in Religious and Values Education.', '', '')],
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


def phone_box(im: Image.Image, thresh: int = 55, frac: float = 0.02) -> tuple:
    """Bounding box of the dark phone bezels in a 3-phone mockup (columns/rows with enough near-black pixels)."""
    mask = im.convert('L').point(lambda v: 255 if v < thresh else 0)
    w, h = mask.size
    cols = list(mask.resize((w, 1), Image.BOX).getdata())
    rows = list(mask.resize((1, h), Image.BOX).getdata())
    xs = [x for x, v in enumerate(cols) if v > 255 * frac]
    ys = [y for y, v in enumerate(rows) if v > 255 * frac]
    return min(xs), min(ys), max(xs), max(ys)


def save_social_cover(src: Path, dest: Path, size=(1600, 900), phone_h=0.78) -> None:
    """A 16:9 card cover where the three phones are the same height and centred in every campaign: the 1:1 and
    16:9 mockups are scaled so the phone band is 78% of the height, then placed on their own background colour."""
    im = Image.open(src).convert('RGB')
    x0, y0, x1, y1 = phone_box(im)
    w, h = im.size
    corners = [im.getpixel((x, y)) for x in (5, w - 6) for y in (5, h // 2, h - 6)]
    bg = tuple(sorted(c[k] for c in corners)[len(corners) // 2] for k in range(3))
    k = size[1] * phone_h / (y1 - y0)
    scaled = im.resize((round(w * k), round(h * k)), Image.LANCZOS)
    canvas = Image.new('RGB', size, bg)
    canvas.paste(scaled, (round(size[0] / 2 - (x0 + x1) / 2 * k), round(size[1] / 2 - (y0 + y1) / 2 * k)))
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest, 'JPEG', quality=85, optimize=True, progressive=True)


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
            'gloss': '',
            'lang': '',
        })
    return {
        'name': data['productName'],
        'format': data['packageFormat'],
        'highlights': [h for h in data['highlights'] if not NOT_ON_SITE.search(h)],
        'specs': [s for s in data['specs'] if not NOT_ON_SITE.search(f"{s['label']} {s['value']}")],
        'modules': modules,
        '_brand': data['brandName'],
    }


def write(slug: str, entry: dict) -> None:
    (CONTENT / f'{slug}.json').write_text(json.dumps(entry, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def lead(group: str, product: dict, tail: str = '', intro: str = '') -> str:
    """One client-facing line (the folders' own lead copy is addressed to Jefrey). Client and format sit in the specs."""
    hl = (intro or product['highlights'][0]).rstrip('.')
    hl = hl[0].upper() + hl[1:]
    if tail:
        return f'{hl}. {tail}'
    if group == 'packaging':
        return f"{hl}. A+ content modules built to Amazon's specs, the print-ready die-line and product renders."
    return f'{hl}. Print-ready artwork and styled mockups.'


def main() -> None:
    for p in list(ASSETS.iterdir()) if ASSETS.exists() else []:
        shutil.rmtree(p)
    for p in CONTENT.glob('*.json'):
        p.unlink()
    CONTENT.mkdir(parents=True, exist_ok=True)

    order = 0
    for slug, folder, page in CASES:
        order += 1
        product = import_product(slug, SRC / folder)
        if page.get('seq'):  # page/month/brand sets: keep the source order (its 'studio' tag is arbitrary there)
            for m in product['modules']:
                if m['craft'] == 'studio':
                    m['craft'] = ''
        # 'omit': image-name keys to leave out; 'notes': image-name key -> a label shown under that piece (caption, zoom
        # caption and alt). A labelled piece leaves the captionless A+ stack so its label is always visible.
        key = lambda m: Path(m['image']).stem.lower().split('-')
        product['modules'] = [m for m in product['modules'] if not any(k in key(m) for k in page.get('omit', []))]
        for m in product['modules']:
            for k, note in page.get('notes', {}).items():
                if k in key(m):
                    m['subtitle'], m['stack'] = note, False
                    m['alt'] = f"{m['alt']}. {note}"
            for k, gloss in page.get('gloss', {}).items():
                if k in key(m):
                    m['gloss'] = gloss
        if 'specs' in page:
            product['specs'] = page['specs']
        product['specs'] = [x for x in product['specs'] if x['label'] not in page.get('skip_specs', [])]
        if 'retitle' in page:  # spelling fixes across every text field of the case
            text = json.dumps(product, ensure_ascii=False)
            for old, new in page['retitle']:
                text = text.replace(old, new)
            product = json.loads(text)
        brand = product.pop('_brand')
        group = page.get('group', 'packaging')
        # One spelling for the Noor's range (the source folders spell it three ways).
        client = page.get('client', "Noor's Gourmet Food" if brand.lower().startswith('noor') else brand)
        write(slug, {
            'title': page.get('title', product['name']),
            'group': group,
            'featured': page.get('featured', False),
            'order': order,
            'client': client,
            'category': page.get('category', 'Packaging · A+ Content'),
            'year': page.get('year', ''),
            'summary': lead(group, product, page.get('tail', ''), page.get('intro', '')),
            'products': [product],
        })

    for n, (slug, title, folders, context) in enumerate(SOCIAL):
        hero, posts, feed = None, [], []
        for i in folders:
            folder = SRC / 'Social-Media-Post' / str(i)
            # S4.jpg and S5.jpg are swapped in the source: S4 shows set 5's posts and S5 shows set 4's (Marites' UX check).
            j = MOCKUP_FROM.get(i, i)
            save_master(SRC / 'Social-Media-Post' / str(j) / f'S{j}.jpg', ASSETS / slug / f's{i}-mockup.jpg')
            m = {'image': f'/src/assets/work/{slug}/s{i}-mockup.jpg', 'title': 'Facebook, Instagram and X preview',
                 'subtitle': 'In the feed', 'role': '', 'dimensions': '', 'stack': False, 'craft': 'composite', 'pitch': '',
                 'alt': f'{title}: three phones showing the posts on Facebook, Instagram and X.', 'gloss': '', 'lang': ''}
            if hero is None:
                hero = m
                save_social_cover(SRC / 'Social-Media-Post' / str(j) / f'S{j}.jpg', ASSETS / slug / 'cover.jpg')
            else:
                feed.append(m)
            for stem, ptitle, words, gloss, lang in POSTS[i]:
                out = f's{i}-{stem.lower().replace("_", "-")}.jpg'  # folder prefix: Poster_3/7/8 repeat across folders
                save_master(folder / f'{stem}.jpg', ASSETS / slug / out)
                posts.append({'image': f'/src/assets/work/{slug}/{out}', 'title': ptitle, 'subtitle': 'Feed post',
                              'role': '', 'dimensions': '', 'stack': False, 'craft': '', 'pitch': '',
                              'alt': words + (f' (In English: {gloss})' if gloss else ''), 'gloss': gloss, 'lang': lang})
        write(slug, {
            'title': title, 'group': 'social', 'featured': n == 0, 'order': 100 + n,
            'cover': f'/src/assets/work/{slug}/cover.jpg',
            'client': SOCIAL_CLIENT[folders[0]], 'category': 'Social', 'year': '',
            'summary': context,
            'products': [{'name': title, 'format': f'{len(posts)} posts', 'highlights': [], 'specs': [],
                          'modules': [hero, *posts, *feed]}],
        })


if __name__ == '__main__':
    main()
