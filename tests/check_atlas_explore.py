"""Verify regional atlas controls and safe public pin-navigation enhancements."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent.parent
map_page=(ROOT/'_site/map/index.html').read_text(encoding='utf-8')
js=(ROOT/'_site/assets/map.js').read_text(encoding='utf-8')
for attr in ('atlas-area','atlas-focus-area','atlas-trail','atlas-trail-status','atlas-trail-previous','atlas-trail-next','atlas-share-place','atlas-share-status'):
    assert 'id="'+attr+'"' in map_page, 'Missing atlas control: '+attr
for marker in ("AREA_VIEWS","TRAILS","isPublic(loc)","mapUrlFor","showTrailStep","beginTrail"):
    assert marker in js, 'Missing atlas navigation function: '+marker
assert "fictional" not in map_page.lower()
assert "their order is not a measured travel route" in map_page
assert "views follow the chart" in map_page
assert "const url=mapUrlFor(loc.id).href;" in js
assert "document.querySelectorAll('.atlas-pin').forEach" in js
# High precision map controls should preserve the same established map data.
assert 'const MAX_ZOOM = 12;' in js
assert 'clamp(view.zoom*multiplier,1,MAX_ZOOM)' in js
assert 'loc.x = Number(x.toFixed(3)); loc.y = Number(y.toFixed(3));' in js
assert "viewport.addEventListener('lostpointercapture',endPointer);" in js
assert 'distance:mid.distance' in js
for control in ('atlas-edit-toggle', 'atlas-coordinate-x', 'atlas-coordinate-y',
                'atlas-apply-position', 'atlas-center-position', 'atlas-nudge-step'):
    assert 'id="'+control+'"' in map_page, 'Missing fine placement control: '+control
for direction in ('left','up','down','right'):
    assert 'data-atlas-nudge="'+direction+'"' in map_page
assert 'function previewPosition(x,y)' in js
assert 'function syncPositionFields(loc)' in js
assert 'state.position = {id:loc.id,x:loc.x,y:loc.y}' in js
assert 'const dx=direction' in js
assert 'id="atlas-edit-toggle"' in map_page
# Zooming must not make pin emblems cover progressively more of the chart.
css=(ROOT/'_site/assets/map.css').read_text(encoding='utf-8')
assert "pinsEl.style.setProperty('--atlas-pin-counter-scale'" in js
assert "pinsEl.style.setProperty('--atlas-pin-visible-size'" in js
assert 'Math.max(21, 29 - 3 * Math.log2(view.zoom))' in js
assert 'scale(var(--atlas-pin-counter-scale,1))' in css
assert 'width:var(--atlas-pin-visible-size,29px)' in css
assert 'pinShapes' in js and '<svg class="atlas-pin-symbol"' in js
assert '.atlas-pin-art{fill:none;stroke:' in css
assert '.atlas-viewport.is-positioning .atlas-pin{pointer-events:none}' in css
import yaml
locations = yaml.safe_load((ROOT/'data/avalor-map.yml').read_text(encoding='utf-8'))['locations']
tumbledown = next((item for item in locations if item['id']=='tumbledown'), None)
assert tumbledown and tumbledown['article']=='tumbledown'
# The DM may place Tumbledown in Pages CMS after this feature ships.
# Both states are valid: fully unplaced and hidden, or fully located with
# explicit publication controls. Do not pin the build to draft-era values.
coordinates = (tumbledown.get('x'), tumbledown.get('y'))
assert (coordinates[0] is None) == (coordinates[1] is None), "Tumbledown needs both X and Y"
if coordinates[0] is None:
    assert tumbledown['published'] is False, "Unplaced Tumbledown cannot be shown to players"
else:
    assert all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in coordinates), "Tumbledown coordinates out of bounds"
    assert isinstance(tumbledown.get('published'), bool), "Publication must be explicitly true/false"
    assert isinstance(tumbledown.get('provisional'), bool), "Provisional status must be explicitly true/false"
assert 'southwestern edge' in tumbledown['description'].lower()
assert 'Heaven' in tumbledown['description'] and 'Osmo' in tumbledown['description']
print('Atlas regional navigation smoke tests passed.')
