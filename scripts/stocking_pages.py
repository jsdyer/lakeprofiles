"""Publish Ontario and Manitoba fish-stocking histories by waterbody."""
from html import escape
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

BASE = 'https://coolcode.ca/lakeprofiles/'
SOURCE = {'ON': 'https://data.ontario.ca/dataset/fish-stocking', 'MB': 'https://open.canada.ca/data/en/dataset/2fda620c-899c-f5c8-8ba2-ab56b299e38e'}


def page(title, url, body, prefix):
    return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · Lake Profiles</title><meta name="description" content="{escape(title, quote=True)} using provincial fish-stocking records."><link rel="canonical" href="{url}"><link rel="icon" href="{prefix}lake.svg"><link rel="stylesheet" href="{prefix}style.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body class="stock" data-tool-id="lakeprofiles"><header><a href="https://coolcode.ca/">CoolCode.ca</a> <a href="{prefix}">Lake Profiles</a></header><main><h1>{escape(title)}</h1>{body}<p>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p></main></body></html>'''


def build_stocking(root, stage):
    data = json.loads((Path(root) / 'web/data/stocking.json').read_text(encoding='utf-8'))
    directory = Path(stage) / 'stocking'
    directory.mkdir()
    routes, links = [], []
    for lake in data['lakes']:
        slug = lake['slug']
        if not re.fullmatch(r'[a-f0-9]{16}', slug):
            raise ValueError('Invalid waterbody route')
        folder = directory / slug
        folder.mkdir()
        title = f'{lake["name"]} fish stocking, {lake["province"]}'
        events = ''.join(f'<tr><td>{escape(str(event["year"] or "Unknown"))}</td><td>{escape(event["species"] or "Not recorded")}</td><td>{escape(event["stage"] or "Not recorded")}</td><td>{escape(str(event["number"]) if event["number"] is not None else "Not recorded")}</td></tr>' for event in lake['events'])
        body = f'''<p>{escape(lake['region'])} · Waterbody identifier {escape(lake['id'])}. Snapshot retrieved {escape(data['retrieved'])}.</p><p>These are stocking events reported by the province. They do not measure the fish currently present or set fishing regulations.</p><div style="overflow-x:auto"><table><thead><tr><th>Year</th><th>Species</th><th>Life stage</th><th>Number stocked</th></tr></thead><tbody>{events}</tbody></table></div><p><a href="{SOURCE[lake['province']]}">Original provincial dataset</a> · <a href="../">Find another waterbody</a> · <a href="https://coolcode.ca/salmonlines/">Explore Salmon Lines</a></p>'''
        url = BASE + 'stocking/' + slug + '/'
        (folder / 'index.html').write_text(page(title, url, body, '../../'), encoding='utf-8')
        links.append(f'<li><a href="./{slug}/">{escape(lake["name"])}</a> · {escape(lake["region"])}, {lake["province"]}</li>')
        if lake['name'] != 'Unnamed waterbody' and len(lake['events']) > 1:
            routes.append(url)
    body = f'''<p>Search {len(data['lakes']):,} waterbodies with Ontario or Manitoba stocking records. Similar names can refer to different lakes, so check the region and source identifier.</p><p>Retrieved {escape(data['retrieved'])}. Ontario records cover the provincial recreational stocking dataset; Manitoba records include earlier historical events.</p><label for="lake-province">Province <select id="lake-province"><option value="MB">Manitoba</option><option value="ON">Ontario</option></select></label><label for="lake-query">Lake or region <input id="lake-query" type="search" value="Arrow Lake"></label><p id="lake-status" role="status">Loading stocking records…</p><ul id="lake-results"></ul><h2>Browse waterbodies</h2><ul>{''.join(links)}</ul><p>Sources: <a href="{SOURCE['ON']}">Ontario fish stocking</a> and <a href="{SOURCE['MB']}">Manitoba waterbody stocking records</a>. Open Government Licence – Ontario and Manitoba OpenMB terms apply respectively.</p><script type="module" src="../stocking.mjs"></script>'''
    (directory / 'index.html').write_text(page('Ontario and Manitoba fish stocking', BASE + 'stocking/', body, '../'), encoding='utf-8')
    sitemap_path = Path(stage) / 'sitemap.xml'
    tree = ET.parse(sitemap_path)
    namespace = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    for url in [BASE + 'stocking/'] + routes:
        ET.SubElement(ET.SubElement(tree.getroot(), namespace + 'url'), namespace + 'loc').text = url
    tree.write(sitemap_path, encoding='utf-8', xml_declaration=True)
