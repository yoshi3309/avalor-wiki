"""Check indexability, sitemap output, navigation, media references and HTML integrity."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json

ROOT=Path(__file__).resolve().parent.parent
SITE=ROOT/'_site'
BASE='https://yoshi3309.github.io/avalor-wiki/'
report=json.loads((SITE/'quality-report.json').read_text(encoding='utf-8'))
assert report['pages_checked']>=140, report
assert report['local_references_checked']>1000, report
assert report['missing_image_alt']==0, report
assert report['duplicate_ids']==0, report
assert report['issue_count']==0, '\n'.join(report['issues'][:100])

root=ET.parse(SITE/'sitemap.xml').getroot()
ns={'sm':'http://www.sitemaps.org/schemas/sitemap/0.9'}
urls=[el.text for el in root.findall('./sm:url/sm:loc',ns)]
assert len(urls)>130, len(urls)
assert len(urls)==len(set(urls)), 'Sitemap includes duplicate canonical URLs'
assert all(url.startswith(BASE) for url in urls)
assert all(url.endswith('/') for url in urls)
assert BASE in urls
assert BASE+'map/' in urls
assert BASE+'chronicle/' in urls
assert BASE+'gazette/' in urls
assert BASE+'gazette/the-truth-in-the-margins/' in urls
assert BASE+'archive/' not in urls
assert BASE+'start/' in urls
assert BASE+'compare/' in urls
assert BASE+'gallery/' in urls
assert BASE+'exhibits/' in urls
assert BASE+'articles/lavitz-shawe/' in urls
assert all('/assets/' not in url for url in urls), 'Sitemap contains resources'
assert all('/index.html' not in url for url in urls)
assert all('/articles/rynhold-park/' not in url for url in urls), 'Retired redirect indexed'

# Canonical location spelling changed; historical bookmarks still resolve.
assert BASE + 'articles/tumbledown/' in urls, 'Correct Tumbledown article missing from sitemap'
assert BASE + 'articles/tumbletown/' not in urls, 'Legacy spelling must not be indexed'
canonical_place = (SITE/'articles'/'tumbledown'/'index.html').read_text(encoding='utf-8')
legacy_place = (SITE/'articles'/'tumbletown'/'index.html').read_text(encoding='utf-8')
assert 'Tumbledown' in canonical_place
assert 'http-equiv="refresh"' in legacy_place
assert '../../articles/tumbledown/' in legacy_place
assert 'name="robots" content="noindex"' in legacy_place

# NotebookLM compilation: public article text, category completeness, no duplicate indexing.
import re
import html as html_library
source_index=json.loads((SITE/'search-index.json').read_text(encoding='utf-8'))
public_articles=[a for a in source_index if a['type']=='article']
notebook_groups={
    'kingdoms-places':'Kingdoms & Places',
    'people-legends':'People & Legends',
    'organizations-factions':'Organizations & Factions',
    'history-chronicles':'History & Chronicles',
    'faith-magic-cosmology':'Faith, Magic & Cosmology',
}
assert (SITE/'notebooklm'/'index.html').is_file()
found=set()
for group, category in notebook_groups.items():
    compiled=(SITE/'notebooklm'/group/'index.html').read_text(encoding='utf-8')
    assert 'name="robots" content="noindex,follow"' in compiled
    assert '<main>' in compiled and '</main>' in compiled
    expected=[a for a in public_articles if a['category']==category]
    assert expected, group
    for article in expected:
        slug=article['slug']
        assert ('id="'+slug+'"') in compiled, (group, slug)
        assert 'https://yoshi3309.github.io/avalor-wiki/articles/'+slug+'/' in compiled
        assert slug not in found, slug
        found.add(slug)
assert found=={a['slug'] for a in public_articles}, 'NotebookLM missing articles'
assert 'Lavitz Shawe' in (SITE/'notebooklm'/'people-legends'/'index.html').read_text(encoding='utf-8')
assert all('/notebooklm/' not in u for u in urls), 'Duplicate text export must not be indexed'

robots=(SITE/'robots.txt').read_text(encoding='utf-8')
assert 'Sitemap: '+BASE+'sitemap.xml' in robots
assert 'User-agent: *' in robots
home=(SITE/'index.html').read_text(encoding='utf-8')
assert 'id="main-content" class="site-main" tabindex="-1"' in home
assert 'href="#main-content"' in home
assert 'assets/maintenance.css' in home

# Editorial display should never expose development-only placeholder language.
for page in (SITE/'articles').glob('*/index.html'):
    html=page.read_text(encoding='utf-8')
    assert 'Public historical attribution under review.' not in html, page
    assert 'Interpretations reflect the testimony and records available to the scholars of this age.' not in html, page
    assert 'The archive records what may be known, while acknowledging the limits of surviving evidence.' not in html, page
    assert 'creator approval in November 2026' not in html.lower(), page
    assert 'player-character' not in html.lower(), page

print('Site quality passed:',len(urls),'canonical sitemap pages;',
      report['pages_checked'],'HTML pages;',
      report['local_references_checked'],'checked local references; zero broken links or missing alt.')
