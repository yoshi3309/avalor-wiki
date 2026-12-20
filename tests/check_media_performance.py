"""Build-time checks for responsive public artwork and preserved CMS sources."""
from __future__ import annotations
import json
import sys
from filecmp import cmp
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
SITE=ROOT/'_site'
REPORT=SITE/'media-report.json'
assert REPORT.is_file(),'Missing media optimization build report'
report=json.loads(REPORT.read_text(encoding='utf-8'))
items=report['items']
assert report['image_count']>=35, 'Approved public uploads unexpectedly omitted'
assert report['source_total_bytes']>50_000_000, 'Media source inventory unexpectedly small'
assert report['preview_total_bytes']<report['source_total_bytes'], 'Generated previews are larger than original image sources'
for original, meta in items.items():
    assert original.startswith('assets/uploads/'), original
    src=ROOT/original
    assert src.exists(), 'Missing source '+original
    if meta['modal_original']:
        assert (SITE/original).is_file(), 'Official precision map must remain public'
    else:
        assert not (SITE/original).exists(), 'Unoptimized original leaked into public build: '+original
    assert meta['width']>0 and meta['height']>0
    assert meta['variants'], 'No responsive preview generated for '+original
    seen=set()
    for v in meta['variants']:
        assert v['path'].startswith('assets/optimized/uploads/')
        assert (SITE/v['path']).is_file(),'Missing responsive variant: '+v['path']
        assert 0<v['width']<=meta['width']
        assert v['width'] not in seen and v['height']>0
        assert abs((v['width']/v['height'])-(meta['width']/meta['height']))<0.02
        assert v['bytes']>0
        seen.add(v['width'])

class Pictures(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources=[]
        self.images=[]
        self.links=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='source' and attrs.get('type')=='image/webp': self.sources.append(attrs)
        if tag=='img': self.images.append(attrs)
        if tag=='a': self.links.append(attrs)

def inspect(relative):
    page=SITE/relative
    assert page.is_file(),relative
    parsed=Pictures()
    parsed.feed(page.read_text(encoding='utf-8'))
    return parsed

gallery=inspect('gallery/index.html')
assert len(gallery.sources)>=10, 'Gallery previews not responsive'
assert any('/optimized/uploads/' in a.get('srcset','') for a in gallery.sources)
assert any('loading' in im and im['loading']=='lazy' and im.get('alt') for im in gallery.images), 'Gallery thumbnails need alt and lazy loading'
assert any(a.get('id')=='gallery-original-link' for a in gallery.links), 'Gallery missing original art link'
assert (SITE/'assets/gallery.js').is_file()
assert 'entry.media' in (SITE/'assets/gallery.js').read_text(encoding='utf-8')

article=inspect('articles/lavitz-shawe/index.html')
assert any('/optimized/uploads/' in a.get('srcset','') for a in article.sources), 'Article did not use optimized WebP'
assert any('assets/optimized/uploads/' in im.get('src','') for im in article.images), 'Article fallback is not optimized'
assert any(im.get('alt') for im in article.images if 'assets/optimized/uploads/' in im.get('src',''))
delivery=json.loads((SITE/'media-delivery-report.json').read_text(encoding='utf-8'))
assert delivery['originals_replaced'] >= 100,delivery
assert delivery['bytes_excluded'] > 100_000_000,delivery
assert delivery['published_site_bytes'] < 900_000_000,delivery
# A few legacy extensionless uploads are retained until individually audited.
# Approved podcast audio is not an unoptimized image. Preserve the same
# limits for every non-audio upload, including unknown file types.
assert delivery['remaining_non_audio']['count'] <= 5,delivery
assert delivery['remaining_non_audio']['bytes'] < 15_000_000,delivery
sys.path.insert(0, str(ROOT))
from podcast import AUDIO
uploads = [p for p in (SITE/'assets/uploads').rglob('*') if p.is_file()]
audio = [p for p in uploads if AUDIO.fullmatch(p.relative_to(SITE).as_posix())]
non_audio = [p for p in uploads if p not in audio]
assert delivery['remaining_non_audio'] == {
    'count': len(non_audio), 'bytes': sum(p.stat().st_size for p in non_audio)
}, delivery
assert delivery['remaining_audio'] == {
    'count': len(audio), 'bytes': sum(p.stat().st_size for p in audio)
}, delivery
for path in audio:
    source = ROOT/path.relative_to(SITE)
    assert source.is_file() and cmp(source, path, shallow=False), path
for field in ('count', 'bytes'):
    assert delivery['remaining_originals'][field] == (
        delivery['remaining_audio'][field] + delivery['remaining_non_audio'][field]
    ), delivery

map_meta=items['assets/uploads/avalor-official-map.webp']
assert map_meta['modal_original'], 'High-detail map must preserve original lightbox'
print('Responsive media passed:',report['image_count'],'uploads; potential preview byte savings', report['potential_preview_savings_pct'],'percent.')
