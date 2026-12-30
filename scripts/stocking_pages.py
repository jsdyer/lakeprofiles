"""Publish Ontario and Manitoba fish-stocking histories by waterbody."""
from collections import Counter, defaultdict
from html import escape
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from rainbow import prepare

BASE = 'https://coolcode.ca/lakeprofiles/'
SOURCE = {'ON': 'https://data.ontario.ca/dataset/fish-stocking', 'MB': 'https://open.canada.ca/data/en/dataset/2fda620c-899c-f5c8-8ba2-ab56b299e38e'}


def page(title, url, body, prefix):
    return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · Lake Profiles</title><meta name="description" content="{escape(title, quote=True)} using provincial fish-stocking records."><link rel="canonical" href="{url}"><link rel="icon" href="{prefix}lake.svg"><link rel="stylesheet" href="{prefix}style.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body class="stock" data-tool-id="lakeprofiles"><header><a href="https://coolcode.ca/">CoolCode.ca</a> <a href="{prefix}">Lake Profiles</a></header><main><h1>{escape(title)}</h1>{body}<p>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p></main></body></html>'''


PROVINCES = {'MB': 'Manitoba', 'ON': 'Ontario'}


def region(lake):
    value = lake['region'].strip()
    return value.title() if value.isupper() else value


def group_key(lake):
    first = lake['name'][:1].upper()
    return lake['province'] + '-' + (first if re.fullmatch('[A-Z]', first) else 'other')


def name_key(name):
    # Group forms such as Red Bark and Redbark, keeping the source spelling on display.
    return ''.join(name.casefold().split())


def browse_index(lakes):
    """Qualify same-name waterbodies and select neighbours from real stocking records."""
    names = defaultdict(list)
    areas = defaultdict(list)
    species = defaultdict(list)
    by_letter = defaultdict(list)
    for lake in sorted(lakes, key=lambda l: (l['name'].casefold(), region(l).casefold(), l['id'])):
        slug, province = lake['slug'], lake['province']
        if not re.fullmatch(r'[a-f0-9]{16}', slug):
            raise ValueError('Invalid waterbody route')
        names[province, name_key(lake['name'])].append(slug)
        if region(lake):
            areas[province, region(lake).casefold()].append(slug)
        for fish in sorted({e['species'].strip().casefold() for e in lake['events'] if e['species']}):
            if fish:
                species[province, fish].append(slug)
        by_letter[group_key(lake)].append(slug)

    # Rotate through the sorted groups so that the first record is never a catch-all.
    related = defaultdict(dict)
    for groups, category in ((areas, 'region'), (species, 'species')):
        for (_, value), slugs in groups.items():
            for i, slug in enumerate(slugs):
                for step in (-1, 1):
                    other = slugs[(i + step) % len(slugs)]
                    if other != slug:
                        related[slug].setdefault(other, (category, value))

    same_place = Counter((l["province"], name_key(l["name"]), region(l).casefold()) for l in lakes)
    labels, titles, links = {}, {}, {}
    for lake in lakes:
        slug, name, province = lake['slug'], lake['name'], lake['province']
        peers = names[province, name_key(name)]
        place = ', '.join(filter(None, (region(lake), province)))
        if len(peers) > 1 and (not region(lake) or same_place[province, name_key(name), region(lake).casefold()] > 1):
            place += ' · ' + lake['id']
        labels[slug] = f'{name} — {place}'
        titles[slug] = (f'{name} fish stocking — {place}' if len(peers) > 1
                        else f'{name} fish stocking, {province}')
        links[slug] = [s for s in peers if s != slug]
    if len({t.casefold() for t in titles.values()}) != len(lakes):
        raise ValueError('Ambiguous waterbody titles or duplicate waterbody IDs')
    return labels, titles, links, related, by_letter


def related_html(lake, labels, namesakes, related):
    slug = lake['slug']
    def link(other):
        return f'<a href="../{other}/">{escape(labels[other])}</a>'

    chunks = []
    if namesakes[slug]:
        alternatives = ''.join(f'<li>{link(other)}</li>' for other in namesakes[slug])
        chunks.append(f'<details class="namesakes"><summary>Same or similar names in {PROVINCES[lake["province"]]}</summary><ul>{alternatives}</ul></details>')
    items = []
    for other, (kind, value) in related[slug].items():
        if other in namesakes[slug]:
            continue
        reason = ('Same region' if kind == 'region' else f'Also stocked with {escape(value)}')
        items.append(f'<li>{link(other)}<br><small>{reason}</small></li>')
        if len(items) == 4:
            break
    if items:
        chunks.append(f'<nav class="related" aria-label="Related stocking histories"><h2>Compare stocking histories</h2><ul>{"".join(items)}</ul></nav>')
    return ''.join(chunks)


def directory_html(groups, labels, records):
    jumps, sections = [], []
    for province, full_name in PROVINCES.items():
        keys = sorted(k for k in groups if k.startswith(province + '-'))
        if not keys:
            continue
        letters = []
        for key in keys:
            letter = key.split('-')[1]
            heading = 'Other names' if letter == 'other' else letter
            letters.append(f'<a href="#{key}">{heading}</a>')
            rows = []
            for slug in groups[key]:
                lake = records[slug]
                rows.append(f'<li><a href="./{slug}/" data-id="{escape(lake["id"])}" data-events="{len(lake["events"])}">{escape(labels[slug])}</a></li>')
            sections.append(f'<section id="{key}" data-province="{province}"><h3>{full_name} · {heading}</h3><ul>{"".join(rows)}</ul><a href="#browse">Back to the alphabet</a></section>')
        jumps.append(f'<nav aria-label="{full_name} by name"><strong>{full_name}</strong>{"".join(letters)}</nav>')
    return f'<h2 id="browse">Browse waterbodies</h2><div class="letters">{"".join(jumps)}</div><div id="directory">{"".join(sections)}</div>'


def build_stocking(root, stage):
    data = json.loads((Path(root) / 'web/data/stocking.json').read_text(encoding='utf-8'))
    game = prepare(json.loads((Path(root) / 'web/rainbow.json').read_text(encoding='utf-8')), data)
    contests = {l['slug']: item['key'] for item in game['rounds'] for l in item['lakes']}
    directory = Path(stage) / 'stocking'
    directory.mkdir()
    routes = []
    lakes = data['lakes']
    labels, titles, namesakes, related, groups = browse_index(lakes)
    for lake in lakes:
        slug = lake['slug']
        folder = directory / slug
        folder.mkdir()
        title = titles[slug]
        challenge = (f'<p><a href="../../#rainbow={contests[slug]}&amp;view=answer">'
                     'Compare trout totals with lakes sharing this name →</a></p>' if slug in contests else '')
        events = ''.join(f'<tr><td>{escape(str(event["year"] or "Unknown"))}</td><td>{escape(event["species"] or "Not recorded")}</td><td>{escape(event["stage"] or "Not recorded")}</td><td>{escape(str(event["number"]) if event["number"] is not None else "Not recorded")}</td></tr>' for event in lake['events'])
        body = f'''<p>{escape(region(lake))} · Waterbody identifier {escape(lake['id'])}. Snapshot retrieved {escape(data['retrieved'])}.</p>
<p>These are stocking events reported by the province. They do not measure the fish currently present or set fishing regulations.</p>
<p><a href="#history">View {len(lake['events']):,} stocking {"events" if len(lake["events"]) != 1 else "event"}</a> · <a href="../#{group_key(lake)}">Browse {PROVINCES[lake["province"]]} by name</a></p>
{challenge}{related_html(lake, labels, namesakes, related)}
<div id="history" class="scroll"><table><caption>Reported stocking events</caption><thead><tr><th>Year</th><th>Species</th><th>Life stage</th><th>Number stocked</th></tr></thead><tbody>{events}</tbody></table></div>
<p><a href="{SOURCE[lake['province']]}">Original provincial dataset</a> · <a href="../">Find another waterbody</a> · <a href="https://coolcode.ca/salmonlines/">Explore Salmon Lines</a></p>'''
        url = BASE + 'stocking/' + slug + '/'
        (folder / 'index.html').write_text(page(title, url, body, '../../'), encoding='utf-8')
        if lake['name'] != 'Unnamed waterbody' and len(lake['events']) > 1:
            routes.append(url)
    body = f'''<p>Search {len(lakes):,} waterbodies with Ontario or Manitoba stocking records. Similar names can refer to different lakes, so check the region and source identifier.</p>
<p>Retrieved {escape(data['retrieved'])}. Ontario records cover the provincial recreational stocking dataset. Manitoba records include earlier historical events.</p>
<div id="lake-search" hidden><div class="controls"><label for="lake-province">Province<select id="lake-province"><option value="MB">Manitoba</option><option value="ON">Ontario</option></select></label>
<label for="lake-query">Name, region or identifier<input id="lake-query" type="search" value="Arrow Lake"></label></div>
<p id="lake-status" role="status"></p><ul id="lake-results"></ul></div>
<p><a href="../#rainbow=ontario&amp;view=play">Brook or rainbow trout? Try the Rainbow Lake challenge →</a></p>
{directory_html(groups, labels, {l['slug']: l for l in lakes})}
<p>Sources include <a href="{SOURCE['ON']}">Ontario fish stocking</a> and <a href="{SOURCE['MB']}">Manitoba waterbody stocking records</a>. Open Government Licence – Ontario and Manitoba OpenMB terms apply respectively.</p>
<script type="module" src="../stocking.mjs"></script>'''
    (directory / 'index.html').write_text(page('Ontario and Manitoba fish stocking', BASE + 'stocking/', body, '../'), encoding='utf-8')
    sitemap_path = Path(stage) / 'sitemap.xml'
    tree = ET.parse(sitemap_path)
    namespace = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    for url in [BASE + 'stocking/'] + routes:
        ET.SubElement(ET.SubElement(tree.getroot(), namespace + 'url'), namespace + 'loc').text = url
    tree.write(sitemap_path, encoding='utf-8', xml_declaration=True)
    return game
