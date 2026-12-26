"""floor3dx-rooms-card: embeds a floor3dx card, detects the rooms of its model on request from the
editor, tints and selects a room on a tap, shows the room's controls over the model, and keeps the
embedded card's own bindings. Runs on the demo house (or the private house with ?model=)."""
import json, os, sys
from run import run

OUT = sys.argv[1] if len(sys.argv) > 1 else 'dev/out/rooms'
os.makedirs(OUT, exist_ok=True)

JS = r"""async ([theme]) => {
  const base = window.card;
  const names = []; base._scene.traverse(o => { if (o.isMesh && o.name) names.push(o.name); });
  const room = names.filter(n => /^room_\d+_1$/.test(n));
  // a lamp in a room, so detection has something to place and a tint has something to show
  const card = Object.assign({}, base._config); delete card.style; delete card.type;
  card.entities = room.length ? [
    {entity: 'light.a', type3d: 'light', object_id: room[0], light: {lumens: 600, distance: 300}},
    {entity: 'input_button.room_b', type3d: 'camera', object_id: room[1] || room[0]},
    {entity: 'switch.b', type3d: 'hide', object_id: names.find(n => !/^room_|^wall/.test(n)), hide: {state: 'off'}},
  ] : [];
  const states = {'light.a': {state: 'on', attributes: {brightness: 200, friendly_name: 'Kitchen Lamp'}}, 'switch.b': {state: 'on', attributes: {friendly_name: 'Garage Door'}},
    'input_button.room_b': {state: 'unknown', attributes: {friendly_name: 'Living Room'}}};
  const calls = [];
  const hass = {states, language: 'en', themes: {}, config: {}, user: {}, callService(d, s, data) { calls.push([d, s, data]); return Promise.resolve(); }};
  const el = document.createElement('floor3dx-rooms-card');
  el.preview = true;
  el.setConfig({card, theme, rooms: [], title: 'Rooms test', height: '560px'});
  el.hass = hass;
  const h = document.createElement('div'); h.id = 'shot'; h.style.cssText = 'position:fixed;left:0;top:0;width:900px;height:560px;z-index:99'; document.body.appendChild(h); h.appendChild(el);
  const t0 = performance.now(); while (!(el._embedded && el._embedded._modelready) && performance.now() - t0 < 240000) await new Promise(r => setTimeout(r, 200));
  await new Promise(r => setTimeout(r, 600));
  const out = {embedded: !!(el._embedded && el._embedded._modelready), floorsInModel: room.length};
  out.look = el._embedded._config.look ? el._embedded._config.look.theme : null;
  // 1. detection, as the editor asks for it
  const got = []; const onPrev = (e) => got.push(e.detail); window.addEventListener('floor3dx-rooms-preview', onPrev);
  window.dispatchEvent(new CustomEvent('floor3dx-rooms-editor', {detail: {request: 'detect'}}));
  await new Promise(r => setTimeout(r, 300));
  window.removeEventListener('floor3dx-rooms-preview', onPrev);
  const answer = got.find(d => d.rooms || d.error) || {};
  out.detectError = answer.error || null;
  const rooms = answer.rooms || [];
  out.rooms = rooms.length; out.roomNames = rooms.map(r => r.name);
  out.placed = rooms.reduce((n, r) => n + r.entities.length, 0);
  out.namedFromButton = rooms.some(r => r.name === 'Living Room');
  // 2. configure the rooms, wait for the tints
  el.setConfig({card, theme, rooms, title: 'Rooms test', height: '560px', tint_on: true});
  const t1 = performance.now(); while (!(el._embedded && el._embedded._modelready && el._tints.length) && performance.now() - t1 < 240000) await new Promise(r => setTimeout(r, 200));
  await new Promise(r => setTimeout(r, 400));
  out.tints = el._tints.length;
  out.litTint = el._tints.some(t => t.mesh.visible); // light.a is on: its room is tinted (tint_on)
  out.stencil = el._tints.every(t => t.mesh.material.stencilWrite) && !!el._embedded._renderer.getContext().getContextAttributes().stencil;
  out.pins = el.shadowRoot.querySelectorAll('.pin').length;
  out.pinsPlaced = Array.from(el.shadowRoot.querySelectorAll('.pin')).filter(p => !p.hidden && p.style.left).length;
  // 3. a tap on a room: a point of its floor that is visible (its centre may be behind a wall from
  // this camera), found by raycasting at a few points of the floor
  const target = rooms.find(r => r.entities.length) || rooms[0];
  const cam = el._embedded._camera; cam.updateMatrixWorld();
  const canvas = el._embedded._renderer.domElement; const rect = canvas.getBoundingClientRect();
  const c0 = el._index.centre(target, el._embedded._scene);
  let x = 0, y = 0, found = false;
  const tryAt = (px, pz) => { const v = c0.clone(); v.x = px; v.z = pz; v.project(cam); const sx = rect.left + (v.x + 1) / 2 * rect.width, sy = rect.top + (1 - v.y) / 2 * rect.height;
    const hits = el._embedded._getintersect({offsetX: sx - rect.left, offsetY: sy - rect.top}); if (hits.length && hits[0].object.name === target.floors[0]) { x = sx; y = sy; found = true; } };
  outer: for (const dx of [0, 40, -40, 80, -80, 120, -120, 160, -160]) for (const dz of [0, 40, -40, 80, -80, 120, -120, 160, -160]) { tryAt(c0.x + dx, c0.z + dz); if (found) break outer; }
  out.tapFound = found;
  const pd = new PointerEvent('pointerdown', {clientX: x, clientY: y, bubbles: true, composed: true, pointerType: 'touch'});
  const pu = new PointerEvent('pointerup', {clientX: x, clientY: y, bubbles: true, composed: true, pointerType: 'touch'});
  const tapped = el._slots[0].el._renderer.domElement; tapped.setPointerCapture = tapped.releasePointerCapture = () => {}; /* a simulated pointer cannot be captured */ tapped.dispatchEvent(pd); tapped.dispatchEvent(pu); // taps count on the canvas only (2.19.6)
  await new Promise(r => setTimeout(r, 200));
  out.selected = el._room; out.target = target.id;
  out.panel = !!el.shadowRoot.querySelector('.panel');
  // the panel is as tall as its contents (a room with one or two tiles gets a short panel), never taller than the card
  const pr = (el.shadowRoot.querySelector('.panel') || el).getBoundingClientRect(), cr = el.getBoundingClientRect();
  out.panelFits = pr.height > 100 && pr.height <= cr.height - 74 + 1;
  out.panelHugs = pr.height < cr.height - 100;
  out.tilesShown = el.shadowRoot.querySelectorAll('.tile').length;
  out.selectedTint = el._tints.some(t => t.room.id === target.id && t.mesh.visible && t.mesh.material.opacity >= 0.5);
  // 4. a control in the panel calls the service
  const toggle = el.shadowRoot.querySelector('.tile button[data-action=toggle]');
  await new Promise(r => setTimeout(r, 600)); // past the guard on a click right after a tap (2.13.2)
  if (toggle) toggle.click();
  await new Promise(r => setTimeout(r, 100));
  out.calls = calls.map(c => c[0] + '.' + c[1]);
  // 5. the panel's colours come from the theme
  const cs = getComputedStyle(el); out.stageVar = cs.getPropertyValue('--f3r-stage').trim(); out.lightClass = el.classList.contains('light');
  // 6. the editor: renders its four sections and the theme swatches, and gets the preview's objects;
  //    its scanner finds a floor3d card wrapped in an entity-reference wrapper and resolves the tokens
  const dashboards = {null: {views: [
    {title: 'Controls', cards: [{type: 'entities', card_reference_id: 'lights', entities: [{entity: 'light.a', entity_reference_id: 'lights.kitchen'}], entity_reference_extra: {'fans.hall': 'fan.hall'}}]},
    {title: 'Test 3D', cards: [{type: 'custom:dashboard-entity-reference', card: Object.assign({}, card, {type: 'custom:floor3dx-card',
      entities: [{entity: '[[entity:lights.kitchen]]', type3d: 'light', object_id: room[0], light: {lumens: 500}}, {entity: '[[entity:fans.hall]]', type3d: 'rotate', object_id: names[5]}, {entity: '[[entity:nope.missing]]', type3d: 'text', object_id: names[6]}]})}]},
  ]}};
  const edHass = Object.assign({}, hass, {callWS: (m) => Promise.resolve(m.type === 'lovelace/dashboards/list' ? [] : m.type === 'lovelace/config' ? dashboards[m.url_path] : null)});
  const ed = document.createElement('floor3dx-rooms-card-editor'); ed.hass = edHass; ed.setConfig({card, theme, rooms});
  const eh = document.createElement('div'); eh.style.cssText = 'position:fixed;left:0;top:0;width:400px;z-index:100;opacity:0'; document.body.appendChild(eh); eh.appendChild(ed);
  await new Promise(r => setTimeout(r, 300));
  out.editorSections = ed.shadowRoot.querySelectorAll('details[data-section]').length;
  out.editorSwatches = ed.shadowRoot.querySelectorAll('.sw').length;
  out.editorRooms = ed.shadowRoot.querySelectorAll('details.room').length;
  out.editorObjects = ed.shadowRoot.querySelectorAll('#f3r-objects option').length;
  await ed._scan();
  const f = (ed._found || [])[0] || {};
  out.scanFound = (ed._found || []).length; out.scanResolved = f.card && f.card.entities && f.card.entities[0].entity === 'light.a' && f.card.entities[1].entity === 'fan.hall';
  out.scanUnresolved = f.unresolved; out.scanMeta = f.card && ('card_reference_id' in f.card || JSON.stringify(f.card).includes('entity_reference'));
  eh.remove();
  // 7. detection on a card whose rows still carry tokens: the row's type3d decides
  const tokenCard = Object.assign({}, card, {entities: [{entity: '[[entity:lights.kitchen]]', type3d: 'light', object_id: room[0], light: {lumens: 500}}, {entity: '[[entity:x.sensor]]', type3d: 'text', object_id: room[0]}]});
  const el2 = document.createElement('floor3dx-rooms-card'); el2.preview = true; el2.setConfig({card: tokenCard, theme, rooms: []}); el2.hass = hass;
  const h2 = document.createElement('div'); h2.style.cssText = 'position:fixed;left:0;top:0;width:400px;height:300px;opacity:0'; document.body.appendChild(h2); h2.appendChild(el2);
  const t2 = performance.now(); while (!(el2._embedded && el2._embedded._modelready) && performance.now() - t2 < 240000) await new Promise(r => setTimeout(r, 200));
  out.previewMergeOff = el2._embedded._config.merge_static === 'no';
  out.panelLinesSkipped = /texts/.test(String(el2._embedded._config.look && el2._embedded._config.look.edge_skip)) && /ceilings/.test(String(el2._embedded._config.look.edge_skip));
  const skipped = el2._embedded._edgeSkipNames ? el2._embedded._edgeSkipNames() : new Set();
  const ceilings = names.filter(n => /^room_\d+_2$/.test(n));
  out.ceilingsSkipped = ceilings.length > 0 && ceilings.every(n => skipped.has(n)) && !skipped.has(room[1] || room[0]);
  const got2 = []; const onPrev2 = (e) => got2.push(e.detail); window.addEventListener('floor3dx-rooms-preview', onPrev2);
  // only el2 should answer: detach el's listener by removing it first
  h.remove();
  window.dispatchEvent(new CustomEvent('floor3dx-rooms-editor', {detail: {request: 'detect'}}));
  await new Promise(r => setTimeout(r, 300)); window.removeEventListener('floor3dx-rooms-preview', onPrev2);
  const a2 = got2.find(d => d.rooms) || {rooms: []};
  out.tokenPlaced = a2.rooms.reduce((n, r) => n + r.entities.length, 0);
  out.tokenPlacedIsLight = a2.rooms.some(r => r.entities.some(e => e.entity === '[[entity:lights.kitchen]]'));
  h2.remove(); document.body.appendChild(h);
  el._embedded._render && el._embedded._render();
  window.shot = h; return out;
}"""

if __name__ == '__main__':
    theme = os.environ.get('THEME', 'midnight-teal')
    model = os.environ.get('MODEL', '')
    query = f'path=/dev/private/&model={model}' if model else ''
    def after(page):
        r = page.evaluate(JS, [theme])
        page.wait_for_timeout(400)
        page.screenshot(path=f'{OUT}/rooms-{theme}.png', clip={'x': 0, 'y': 0, 'width': 900, 'height': 560}, timeout=120000)
        return r
    result, errors = run(query=query, after=after, timeout_ms=300000)
    print(json.dumps(result)); print(errors[:3])
    r = result
    ok = True
    def check(name, cond):
        global ok
        print(('PASS ' if cond else 'FAIL ') + name)
        ok = ok and cond
    check('embedded floor3dx card loads the model with the theme', r['embedded'] and r['look'])
    check('detection finds the rooms and places the lamp', r['rooms'] == r['floorsInModel'] and r['rooms'] > 0 and r['placed'] >= 1 and not r['detectError'])
    check('a room is named after the camera / button bound to its floor', r['namedFromButton'])
    check('tint meshes exist, the lit room is tinted with tint_on, stencil buffer present', r['tints'] > 0 and r['litTint'] and r['stencil'])
    check('pins placed on the model', r['pins'] == r['rooms'] and r['pinsPlaced'] > 0)
    check('a tap selects the room and opens its panel', r['selected'] == r['target'] and r['panel'] and r['tilesShown'] >= 1 and r['selectedTint'])
    check('a tile toggles its entity', 'light.turn_off' in r['calls'])
    check('the panel is sized to its contents, within the card', r['panelFits'] and r['panelHugs'])
    check('theme colours applied', r['stageVar'] and not r['lightClass'])
    check('the editor renders, with 41 theme swatches, the rooms, and the model\'s objects from the preview', r['editorSections'] == 4 and r['editorSwatches'] == 41 and r['editorRooms'] == r['rooms'] and r['editorObjects'] > 0)
    check('scanner resolves the wrapper\'s tokens from the dashboard sources and reports the unresolved one', r['scanFound'] == 1 and r['scanResolved'] and r['scanUnresolved'] == ['nope.missing'] and not r['scanMeta'])
    check('preview keeps merge_static off and skips lines on text/picture panels and ceilings', r['previewMergeOff'] and r['panelLinesSkipped'] and r['ceilingsSkipped'])
    check('detection places a token row by its type3d (light yes, text no)', r['tokenPlaced'] == 1 and r['tokenPlacedIsLight'])
    check('no page errors', not errors)
    raise SystemExit(0 if ok else 1)
