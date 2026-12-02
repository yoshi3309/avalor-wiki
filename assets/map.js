(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const dataTag = el('atlas-data');
  if (!dataTag) return;
  const data = JSON.parse(dataTag.textContent);
  const WIDTH = 1448, HEIGHT = 1086;
  // Zoom is relative to the map fitted in its viewport; this is not a pixel-perfect scale.
  // Deep zoom enables precise landmark placement without changing approved coordinates.
  const MAX_ZOOM = 12;
  const viewport = el('atlas-viewport'), scene = el('atlas-scene');
  const mapImage = el('atlas-image'), fallback = el('atlas-fallback');
  const pinsEl = el('atlas-pins'), listEl = el('atlas-location-list'), detail = el('atlas-detail');
  const search = el('atlas-search'), count = el('atlas-count'), readout = el('atlas-zoom-readout');
  const editPanel = el('atlas-editor'), editToggle = el('atlas-edit-toggle');
  const editSelect = el('atlas-edit-location'), editOutput = el('atlas-edit-output');
  const copyButton = el('atlas-copy-position');
  const coordinateX = el('atlas-coordinate-x'), coordinateY = el('atlas-coordinate-y');
  const applyPositionButton = el('atlas-apply-position'), centerPositionButton = el('atlas-center-position');
  const nudgeStep = el('atlas-nudge-step');
  const areaSelect = el('atlas-area'), areaButton = el('atlas-focus-area');
  const trailSelect = el('atlas-trail'), trailStatus = el('atlas-trail-status');
  const trailPrevious = el('atlas-trail-previous'), trailNext = el('atlas-trail-next'), trailClear = el('atlas-trail-clear');
  const shareButton = el('atlas-share-place'), shareStatus = el('atlas-share-status');
  // All area anchors and trail stops are existing public map IDs, not invented coordinates.
  // The trails are thematic reading sequences; no journey, road, timing or borders is implied.
  const AREA_VIEWS = {
    capital:{anchor:'renada',zoom:2.4},
    mountains:{anchor:'spine-of-the-world',zoom:2.0},
    western:{anchor:'cove-city',zoom:2.1},
    eastern:{anchor:'briyans-autumn',zoom:2.0},
    southern:{anchor:'taveras',zoom:2.1}
  };
  const TRAILS = {
    founding:{label:'The Founding and Its Aftermath',stops:['lord-osmos-tower','heroes-hill','renada']},
    six:{label:'Echoes of the Six',stops:['heavens-heart','black-tower','wayword-sun']},
    river:{label:'Communities of the Rhys',stops:['renada','taveras','river-city']}
  };
  let activeTrail = null, trailIndex = -1;
  let historicalPins = new Set();

  // The public atlas displays only approved, placed markers. The positioning
  // desk also shows player-safe drafts so the archivist can measure them.
  const locations = data.locations.map(v => ({...v, initiallyUnplaced:!v.placed}));
  // A local preview never becomes a public, approved pin until the actual
  // coordinates are saved in Pages CMS and a fresh site build is loaded.
  const isPublic = loc => Boolean(loc && loc.published && loc.placed && !loc.initiallyUnplaced);
  const accessible = () => locations.filter(v => state.editing || isPublic(v));
  const placementTray = el('atlas-placement-tray');
  const placementItems = el('atlas-placement-items');
  const placementCount = el('atlas-placement-count');
  const placementToggle = el('atlas-placement-toggle');
  const placementNote = el('atlas-placement-note');
  const awaitingPlacement = locations.filter(v => v.initiallyUnplaced);
  let view = {zoom:1, scale:1, x:0, y:0};
  let state = {filter:'all', query:'', selected:null, editing:false, placing:null, position:null, pointer:null};
  const icons = {settlement:'⌂', region:'✦', water:'≈', historic:'⚔︎', institution:'♜'};
  const types = {settlement:'Settlement',region:'Region',water:'Waterway or sea',historic:'Historic site',institution:'Institution'};
  const escape = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const clamp = (n,a,b) => Math.max(a,Math.min(b,n));
  const fit = () => Math.min(viewport.clientWidth/WIDTH,viewport.clientHeight/HEIGHT);
  const pxFor = (value,size) => Number(value)*size/100;
  const find = id => locations.find(v => v.id === id);
  const filtered = () => accessible().filter(v => (state.filter === 'all' || v.type === state.filter) && (v.name+' '+v.description).toLowerCase().includes(state.query));
  function applyTransform() {
    const w = WIDTH*view.scale, h = HEIGHT*view.scale;
    view.x = w <= viewport.clientWidth ? (viewport.clientWidth-w)/2 : clamp(view.x,viewport.clientWidth-w,0);
    view.y = h <= viewport.clientHeight ? (viewport.clientHeight-h)/2 : clamp(view.y,viewport.clientHeight-h,0);
    scene.style.transform = `translate(${view.x}px,${view.y}px) scale(${view.scale})`;
    // Pins live inside the zoomed scene, so counter-scale their hit targets.
    // The visible emblem shrinks further as map detail increases. Both CSS
    // transforms are centered on the marker's true X/Y anchor.
    pinsEl.style.setProperty('--atlas-pin-counter-scale', String(1 / view.scale));
    pinsEl.style.setProperty('--atlas-pin-symbol-scale', String(Math.max(0.42, Math.pow(view.zoom, -0.45))));
    readout.textContent = Math.round(view.zoom*100)+'%';
  }
  function reset() {
    view.zoom = 1; view.scale = fit();
    view.x=(viewport.clientWidth-WIDTH*view.scale)/2;
    view.y=(viewport.clientHeight-HEIGHT*view.scale)/2;
    applyTransform();
  }
  function zoomAt(multiplier,centerX,centerY) {
    const next = clamp(view.zoom*multiplier,1,MAX_ZOOM);
    if (next===view.zoom) return;
    const localX=(centerX-view.x)/view.scale, localY=(centerY-view.y)/view.scale;
    view.zoom=next;view.scale=fit()*view.zoom;
    view.x=centerX-localX*view.scale;view.y=centerY-localY*view.scale;
    applyTransform();
  }
  function focus(loc, targetZoom=2.5) {
    if (!loc || !loc.placed) return;
    if (view.zoom < targetZoom) { view.zoom=targetZoom;view.scale=fit()*view.zoom; }
    view.x=viewport.clientWidth/2-pxFor(loc.x,WIDTH)*view.scale;
    view.y=viewport.clientHeight/2-pxFor(loc.y,HEIGHT)*view.scale;
    applyTransform();
  }
  function mapUrlFor(id) {
    const url=new URL(window.location.href);
    url.searchParams.delete('edit');
    if (id) url.searchParams.set('place',id);
    else url.searchParams.delete('place');
    return url;
  }
  function areaView(id) {
    const viewConfig=AREA_VIEWS[id];
    const loc=viewConfig ? find(viewConfig.anchor) : null;
    if (!isPublic(loc) || state.editing) return;
    // Reset search and filters so the selected area anchor is always visible.
    state.filter='all';state.query='';search.value='';
    document.querySelectorAll('#atlas-filters button').forEach(b=>{
      const active=b.dataset.filter==='all';
      b.classList.toggle('is-active',active);b.setAttribute('aria-pressed',String(active));
    });
    clearTrail();
    view.zoom=viewConfig.zoom;
    view.scale=fit()*view.zoom;
    select(loc.id,false);
    focus(loc,viewConfig.zoom);
    refresh();
    viewport.scrollIntoView({block:'nearest',behavior:(window.matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.readingMotion==='reduce')?'instant':'smooth'});
  }
  function clearTrail() {
    activeTrail=null;trailIndex=-1;trailSelect.value='';
    trailStatus.textContent='Choose a trail to follow its recorded places.';
    trailPrevious.disabled=true;trailNext.disabled=true;trailClear.disabled=true;
    document.querySelectorAll('.atlas-pin.is-trail').forEach(b=>b.classList.remove('is-trail'));
  }
  function showTrailStep(i) {
    if(!activeTrail) return;
    const trail=TRAILS[activeTrail];
    if(!trail || !Number.isInteger(i) || i<0 || i>=trail.stops.length)return;
    const loc=find(trail.stops[i]);
    if(!isPublic(loc))return;
    trailIndex=i;
    state.filter='all';state.query='';search.value='';
    document.querySelectorAll('#atlas-filters button').forEach(b=>{
      const active=b.dataset.filter==='all';
      b.classList.toggle('is-active',active);b.setAttribute('aria-pressed',String(active));
    });
    // Keep thematic stops highlighted without implying roads between them.
    refresh();
    select(loc.id,true);
    trailStatus.textContent=trail.label+' · '+(i+1)+' of '+trail.stops.length+': '+loc.name;
    trailPrevious.disabled=i===0;trailNext.disabled=i===trail.stops.length-1;trailClear.disabled=false;
    document.querySelectorAll('.atlas-pin').forEach(b=>b.classList.toggle('is-trail',trail.stops.includes(b.dataset.id)));
  }
  function beginTrail(id) {
    if(!TRAILS[id] || state.editing){clearTrail();return}
    const stops=TRAILS[id].stops;
    if(!stops.every(stop=>isPublic(find(stop)))) {
      clearTrail();
      trailStatus.textContent='Some trail locations are not yet available on the public map.';
      return;
    }
    activeTrail=id;trailSelect.value=id;
    areaSelect.value='';
    showTrailStep(0);
  }
  function updateDetails() {
    const loc=find(state.selected);
    if (!loc){detail.innerHTML='<span class="atlas-detail-empty">Choose a place to reveal its record.</span>';return}
    const status=!loc.placed ? '<div class="atlas-detail-status">✥ Not yet placed · select this location in the positioning desk</div>' : loc.provisional ? '<div class="atlas-detail-status">◇ Approximate placement · awaiting your confirmation</div>' : '';
    const href=loc.article ? `${data.root}articles/${encodeURIComponent(loc.article)}/${loc.article_anchor ? '#'+encodeURIComponent(loc.article_anchor) : ''}` : null;
    const action=href ? `<a href="${href}">Open the related archive record ↗︎</a>` : '<span class="atlas-detail-no-link">A dedicated record has not yet been added.</span>';
    const subplaces=(loc.subplaces||[]).map(p=>`<a class="atlas-subplace-link" href="${data.root}articles/${encodeURIComponent(p.slug)}/${p.anchor ? '#'+encodeURIComponent(p.anchor) : ''}">${escape(p.name)} ↗︎</a>`).join('');
    const nested=subplaces ? `<section class="atlas-subplaces"><strong>WITHIN THIS LOCATION</strong><div>${subplaces}</div></section>` : '';
    detail.innerHTML=`<div class="atlas-detail-tag">${escape(types[loc.type]||'Location')}</div><h3>${escape(loc.name)}</h3>${status}<p>${escape(loc.description)}</p>${action}${nested}`;
  }
  // Always surface the existing stored coordinates for correction; never
  // auto-save an editing preview back to the public source.
  function syncPositionFields(loc) {
    if (!coordinateX || !coordinateY) return;
    coordinateX.value = loc && loc.placed ? Number(loc.x).toFixed(3) : '';
    coordinateY.value = loc && loc.placed ? Number(loc.y).toFixed(3) : '';
    if (centerPositionButton) centerPositionButton.disabled = !(loc && loc.placed);
    if (copyButton) copyButton.disabled = !(loc && loc.placed && state.editing);
    if (loc && loc.placed && state.editing) state.position = {id:loc.id,x:loc.x,y:loc.y};
  }
  function previewPosition(x,y) {
    const loc = find(state.placing);
    if (!state.editing || !loc || !Number.isFinite(x) || !Number.isFinite(y) ||
        x < 0 || x > 100 || y < 0 || y > 100) {
      editOutput.textContent = 'Enter valid X and Y values between 0 and 100.';
      return false;
    }
    loc.x = Number(x.toFixed(3)); loc.y = Number(y.toFixed(3));
    loc.placed = true; loc.provisional = true;
    state.selected = loc.id;
    state.position = {id:loc.id,x:loc.x,y:loc.y};
    syncPositionFields(loc);
    renderPins();renderList();updateDetails();renderPlacementTray();
    editOutput.textContent = loc.name+' — X: '+loc.x+'% · Y: '+loc.y+'%. LOCAL PREVIEW ONLY. Copy both values to Pages CMS and Save to publish.';
    return true;
  }
  function select(id,shouldFocus=true) {
    if (!find(id) || (!state.editing && !isPublic(find(id)))) return;
    state.selected=id;
    if (state.editing && editSelect) {
      // A link or selection in the location list must also set the active
      // editing target. Otherwise a click can silently move a different pin.
      state.placing=id;
      editSelect.value=id;
      state.position=null;
      copyButton.disabled=true;
      editOutput.textContent='Positioning '+find(id).name+'. Use the map or coordinate controls. Copy X/Y to Pages CMS to save.';
    }
    document.querySelectorAll('.atlas-pin').forEach(node=>node.classList.toggle('is-selected',node.dataset.id===id));
    renderList();updateDetails();renderPlacementTray();
    if (state.editing) syncPositionFields(find(id));
    if(shouldFocus && find(id).placed)focus(find(id));
    const url=new URL(window.location.href);url.searchParams.set('place',id);
    history.replaceState(null,'',url.pathname+url.search+url.hash);
  }
  function renderPins() {
    pinsEl.replaceChildren();
    if (!data.image) return;
    filtered().filter(loc => loc.placed).forEach(loc=>{
      const btn=document.createElement('button');
      btn.type='button';btn.className='atlas-pin'+(loc.provisional?' is-provisional':'')+(loc.initiallyUnplaced?' is-preview':'')+(loc.id===state.selected?' is-selected':'')+(historicalPins.has(loc.id)?' is-historical':'');
      btn.dataset.id=loc.id;btn.dataset.type=loc.type;
      // In the positioning desk, the list/dropdown selects the active marker.
      // Map clicks must reach the coordinate picker even directly over a pin.
      btn.tabIndex=state.editing?-1:0;
      btn.style.left=loc.x+'%';btn.style.top=loc.y+'%';
      btn.setAttribute('aria-label',loc.name+(loc.provisional?' (approximate location)':''));
      btn.innerHTML=`<span class="atlas-pin-symbol" aria-hidden="true">${icons[loc.type]||'✦'}</span><span class="atlas-pin-label">${escape(loc.name)}</span>`;
      btn.addEventListener('click',event=>{event.stopPropagation();if(!state.ignoreClick)select(loc.id)});
      pinsEl.append(btn);
    });
  }
  function renderList() {
    const choices=filtered();
    listEl.innerHTML=choices.length ? choices.map(loc=>`<button type="button" data-id="${escape(loc.id)}" class="${loc.id===state.selected?'is-selected':''}"><span>${escape(loc.name)}${!loc.placed?'<small>✥ Needs placement · not public</small>':loc.provisional?'<small>◇ Approximate location</small>':''}</span><span class="atlas-list-symbol" aria-hidden="true">${icons[loc.type]||'✦'}</span></button>`).join(''):'<p class="atlas-empty">No charted locations match this search.</p>';
    listEl.querySelectorAll('button[data-id]').forEach(button=>button.addEventListener('click',()=>select(button.dataset.id)));
  }
  function renderPlacementTray() {
    if (!placementTray || !awaitingPlacement.length) return;
    placementTray.hidden=false;
    placementCount.textContent=awaitingPlacement.length+' awaiting coordinates';
    placementItems.innerHTML=awaitingPlacement.map(loc=>{
      const active=state.selected===loc.id;
      const status=loc.placed ? '✓ Preview placed' : 'Place on map';
      return `<button type="button" data-place="${escape(loc.id)}" class="${active?'is-current':''}" aria-pressed="${active}"><span>${escape(loc.name)}</span><small>${status} ↗︎</small></button>`;
    }).join('');
    if (state.editing && state.placing) {
      const chosen=find(state.placing);
      placementNote.textContent=chosen
        ? 'Selected: '+chosen.name+'. Click the correct spot on the map. Preview positions are NOT automatically saved.'
        : 'Choose a landmark to place.';
    } else {
      placementNote.textContent='These locations have no approved map position yet. Select a name to place its pin.';
    }
  }
  function refresh(){renderPins();renderList();renderPlacementTray()}
  if (placementTray) {
    placementItems.addEventListener('click', event=>{
      const b=event.target.closest('button[data-place]');
      if (!b) return;
      const id=b.dataset.place;
      if (!state.editing)editToggle.click();
      select(id,false);
      placementTray.classList.add('is-collapsed');
      placementToggle.setAttribute('aria-expanded','false');
      placementToggle.textContent='Show list';
    });
    placementToggle.addEventListener('click',()=>{
      const collapsed=placementTray.classList.toggle('is-collapsed');
      placementToggle.setAttribute('aria-expanded',String(!collapsed));
      placementToggle.textContent=collapsed?'Show list':'Hide list';
    });
  }
  if (data.image) {
    mapImage.src=data.image;
    mapImage.hidden=false;
    mapImage.addEventListener('error',()=>{mapImage.hidden=true;pinsEl.replaceChildren();fallback.hidden=false});
    mapImage.addEventListener('load',()=>{fallback.hidden=true;renderPins()});
  } else fallback.hidden=false;
  count.textContent=locations.filter(isPublic).length;
  refresh();reset();
  if (typeof ResizeObserver !== "undefined") new ResizeObserver(()=>{const prevZoom=view.zoom;reset();if(prevZoom>1){view.zoom=prevZoom;view.scale=fit()*prevZoom;applyTransform()}}).observe(viewport);
  el('atlas-zoom-in').addEventListener('click',()=>zoomAt(1.25,viewport.clientWidth/2,viewport.clientHeight/2));
  el('atlas-zoom-out').addEventListener('click',()=>zoomAt(1/1.25,viewport.clientWidth/2,viewport.clientHeight/2));
  el('atlas-reset').addEventListener('click',reset);
  viewport.addEventListener('wheel',event=>{
    if(!data.image) return;
    event.preventDefault();const rect=viewport.getBoundingClientRect();
    zoomAt(event.deltaY<0?1.17:1/1.17,event.clientX-rect.left,event.clientY-rect.top);
  },{passive:false});
  viewport.addEventListener('keydown',event=>{
    if(event.key==='+'||event.key==='='){event.preventDefault();zoomAt(1.25,viewport.clientWidth/2,viewport.clientHeight/2)}
    if(event.key==='-'){event.preventDefault();zoomAt(.8,viewport.clientWidth/2,viewport.clientHeight/2)}
    const step=36;
    if(event.key==='ArrowLeft'){view.x+=step;event.preventDefault()}
    else if(event.key==='ArrowRight'){view.x-=step;event.preventDefault()}
    else if(event.key==='ArrowUp'){view.y+=step;event.preventDefault()}
    else if(event.key==='ArrowDown'){view.y-=step;event.preventDefault()}
    else return;
    applyTransform();
  });

  // Keep mouse drag-to-pan, and add anchored two-finger pinch-to-zoom on touch.
  // The map, pins and coordinate picker all share the same scene transform.
  // A gesture never commits a placement, and only a distinct tap does.
  const pointers = new Map();
  let pinch = null;
  state.drag=null;state.ignoreClick=false;
  const relativePoint = e => {
    const rect=viewport.getBoundingClientRect();
    return {x:e.clientX-rect.left,y:e.clientY-rect.top};
  };
  const between = (a,b) => ({
    x:(a.x+b.x)/2,
    y:(a.y+b.y)/2,
    distance:Math.max(1,Math.hypot(a.x-b.x,a.y-b.y))
  });
  viewport.addEventListener('pointerdown',e=>{
    if((e.pointerType==='mouse'&&e.button!==0)||e.target.closest('.atlas-placement-tray'))return;
    pointers.set(e.pointerId,relativePoint(e));
    if(pointers.size===2){
      const [a,b]=Array.from(pointers.values()),mid=between(a,b);
      pinch={
        distance:mid.distance,
        zoom:view.zoom,
        mapX:(mid.x-view.x)/view.scale,
        mapY:(mid.y-view.y)/view.scale
      };
      state.drag=null;
      state.ignoreClick=true;
      // Capture only a genuine pinch. Normal taps must keep native click events,
      // including choosing a location in the editor.
      for(const id of pointers.keys()){
        try{viewport.setPointerCapture(id)}catch(_){/* browser may have ended this pointer */}
      }
    }else if(pointers.size===1){
      state.ignoreClick=false;
      if(!e.target.closest('.atlas-pin'))
        state.drag={x:e.clientX,y:e.clientY,panX:view.x,panY:view.y,dragged:false};
    }
  });
  viewport.addEventListener('pointermove',e=>{
    if(!pointers.has(e.pointerId))return;
    pointers.set(e.pointerId,relativePoint(e));
    if(pinch&&pointers.size>=2){
      const [a,b]=Array.from(pointers.values()),mid=between(a,b);
      view.zoom=clamp(pinch.zoom*mid.distance/pinch.distance,1,MAX_ZOOM);
      view.scale=fit()*view.zoom;
      view.x=mid.x-pinch.mapX*view.scale;
      view.y=mid.y-pinch.mapY*view.scale;
      state.ignoreClick=true;
      applyTransform();
      return;
    }
    if(!state.drag||pointers.size!==1)return;
    const dx=e.clientX-state.drag.x,dy=e.clientY-state.drag.y;
    if(Math.hypot(dx,dy)>7)state.drag.dragged=true;
    if(state.drag.dragged){
      state.ignoreClick=true;
      view.x=state.drag.panX+dx;view.y=state.drag.panY+dy;applyTransform();
    }
  });
  const endPointer=e=>{
    pointers.delete(e.pointerId);
    if(pinch){
      // Do not turn the remaining finger into an accidental click or drag.
      state.ignoreClick=true;
      pinch=null;
    }
    state.drag=null;
  };
  viewport.addEventListener('pointerup',endPointer);
  viewport.addEventListener('pointercancel',e=>{endPointer(e);state.ignoreClick=true});
  viewport.addEventListener('lostpointercapture',endPointer);
  viewport.addEventListener('click',e=>{
    if(!state.editing||!state.placing||state.ignoreClick||e.target.closest('.atlas-placement-tray, .atlas-pin'))return;
    const loc=find(state.placing);
    if(!loc)return;
    const rect=scene.getBoundingClientRect();
    if(!rect.width||!rect.height)return;
    const x=(e.clientX-rect.left)/rect.width*100;
    const y=(e.clientY-rect.top)/rect.height*100;
    if(x<0||x>100||y<0||y>100){editOutput.textContent='Click within the illustrated map.';return}
    // Three-decimal percentages match the Keeper's Table positioning precision.
    if (!previewPosition(x,y)) return;
    placementTray.classList.add('is-collapsed');
    placementToggle.setAttribute('aria-expanded','false');
    placementToggle.textContent='Show list';
  });
  document.querySelectorAll('#atlas-filters button').forEach(button=>button.addEventListener('click',()=>{
    state.filter=button.dataset.filter;
    document.querySelectorAll('#atlas-filters button').forEach(b=>{const selected=b===button;b.classList.toggle('is-active',selected);b.setAttribute('aria-pressed',String(selected))});
    refresh();
  }));
  search.addEventListener('input',()=>{state.query=search.value.trim().toLowerCase();refresh()});
  editToggle.addEventListener('click',()=>{
    state.editing=!state.editing;
    if(state.editing){clearTrail();areaSelect.value='';}
    editToggle.setAttribute('aria-pressed',String(state.editing));editPanel.hidden=!state.editing;
    viewport.classList.toggle('is-positioning',state.editing);
    if(state.editing){
      // The unplaced queue is first, so no fictitious coordinates are needed.
      const ordered=[...locations].sort((a,b)=>Number(a.placed)-Number(b.placed)||a.name.localeCompare(b.name));
      editSelect.innerHTML=ordered.map(loc=>`<option value="${escape(loc.id)}">${loc.placed?'':'✥ TO PLACE · '}${escape(loc.name)}</option>`).join('');
      editSelect.value=ordered.find(loc=>!loc.placed)?.id || state.selected || ordered[0]?.id || '';
      state.placing=editSelect.value;
      state.filter='all';state.query='';search.value='';
      document.querySelectorAll('#atlas-filters button').forEach(b=>{const active=b.dataset.filter==='all';b.classList.toggle('is-active',active);b.setAttribute('aria-pressed',String(active))});
      if(state.placing)select(state.placing,false);
      editOutput.textContent='Select a place and click the map or adjust X/Y below. This is only a preview until saved in Pages CMS.';
    }else{
      state.placing=null;state.position=null;copyButton.disabled=true;
      if (coordinateX) coordinateX.value='';if (coordinateY) coordinateY.value='';
      if(!isPublic(find(state.selected)))state.selected=locations.find(isPublic)?.id||null;
      if(state.selected)updateDetails();
      placementTray?.classList.remove('is-collapsed');
      if (placementToggle) {
        placementToggle.setAttribute('aria-expanded','true');
        placementToggle.textContent='Hide list';
      }
    }
    refresh();
  });
  editSelect.addEventListener('change',()=>{
    state.placing=editSelect.value;select(state.placing,false);
    editOutput.textContent='Click the exact point, or adjust the X/Y fields and preview. Changes are local until saved in Pages CMS.';
  });
  applyPositionButton?.addEventListener('click',()=>{
    const x=coordinateX.value.trim(),y=coordinateY.value.trim();
    if (!x || !y) {editOutput.textContent='Enter both coordinates before previewing.';return;}
    previewPosition(Number(x),Number(y));
  });
  centerPositionButton?.addEventListener('click',()=>{const loc=find(state.placing);if(loc?.placed)focus(loc,Math.max(view.zoom,3))});
  document.querySelectorAll('[data-atlas-nudge]').forEach(button=>button.addEventListener('click',()=>{
    const loc=find(state.placing);
    if (!state.editing || !loc?.placed) {editOutput.textContent='First place this location on the map or enter its coordinates.';return;}
    const step=Number(nudgeStep.value), direction=button.dataset.atlasNudge;
    const dx=direction==='left'?-step:direction==='right'?step:0;
    const dy=direction==='up'?-step:direction==='down'?step:0;
    previewPosition(clamp(Number(loc.x)+dx,0,100),clamp(Number(loc.y)+dy,0,100));
  }));
  copyButton.addEventListener('click',async()=>{
    if(!state.position)return;
    const loc=find(state.position.id);
    const text=`${loc.name}\nX: ${state.position.x}\nY: ${state.position.y}\nNext: Enter X/Y in Pages CMS, enable Show marker to players, untick Provisional, and Save.`;
    try {await navigator.clipboard.writeText(text);copyButton.textContent='Copied ✓';setTimeout(()=>copyButton.textContent='Copy coordinates',1700)}
    catch(e){editOutput.textContent=text+' — Clipboard unavailable; copy the coordinates above.'}
  });
  areaButton?.addEventListener('click',()=>areaView(areaSelect.value));
  areaSelect?.addEventListener('change',()=>{if(areaSelect.value)areaView(areaSelect.value)});
  trailSelect?.addEventListener('change',()=>beginTrail(trailSelect.value));
  trailPrevious?.addEventListener('click',()=>showTrailStep(trailIndex-1));
  trailNext?.addEventListener('click',()=>showTrailStep(trailIndex+1));
  trailClear?.addEventListener('click',clearTrail);
  shareButton?.addEventListener('click',async()=>{
    const loc=find(state.selected);
    if(!isPublic(loc)) {
      shareStatus.textContent='Choose a published map location first.';
      return;
    }
    const url=mapUrlFor(loc.id).href;
    try {
      if (!navigator.clipboard?.writeText) throw Error('Clipboard unavailable');
      await navigator.clipboard.writeText(url);
      shareStatus.textContent='Map link copied.';
    } catch (_) {
      shareStatus.textContent='Copy: '+url;
    }
  });
  // Public historical layer can request a spotlight through document events;
  // it cannot create pins, move coordinates, or open draft landmarks.
  document.addEventListener('avalor:history-pins', event => {
    const requested = Array.isArray(event.detail?.ids) ? event.detail.ids : [];
    historicalPins = new Set(requested.filter(id => isPublic(find(id))));
    viewport.classList.toggle('is-history-view', historicalPins.size>0);
    document.querySelectorAll('.atlas-pin').forEach(pin => {
      pin.classList.toggle('is-historical', historicalPins.has(pin.dataset.id));
    });
  });
  document.addEventListener('avalor:history-focus', event => {
    const loc = find(event.detail?.id);
    if (!isPublic(loc) || state.editing) {
      document.dispatchEvent(new CustomEvent('avalor:history-focus-result', {detail:{success:false}}));
      return;
    }
    clearTrail();
    areaSelect.value='';
    state.filter='all';state.query='';search.value='';
    document.querySelectorAll('#atlas-filters button').forEach(button => {
      const active=button.dataset.filter==='all';
      button.classList.toggle('is-active',active);
      button.setAttribute('aria-pressed',String(active));
    });
    refresh();
    select(loc.id,true);
    document.dispatchEvent(new CustomEvent('avalor:history-focus-result', {detail:{success:true,id:loc.id}}));
  });
  const params=new URLSearchParams(window.location.search);
  const editingRequested=params.get('edit')==='1';
  editToggle.hidden=!editingRequested;
  const cartographerDrawer=document.querySelector('.atlas-cartographer-drawer');
  if(cartographerDrawer) cartographerDrawer.hidden=!editingRequested;
  if(editingRequested)editToggle.click();
  const requested=params.get('place');
  if(requested && find(requested))select(requested,true);
  else if(!state.editing && locations.some(isPublic))select(locations.find(v=>v.id==='renada'&&isPublic(v))?.id||locations.find(isPublic).id,false);
})();