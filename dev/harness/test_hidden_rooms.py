"""Rooms on hidden objects (2.19.7, issue #3): an upper storey hidden by a `hide` row has no pin, no tint and
takes no taps; taps go through it to the floor below, also when they land on something that is not a floor;
the Rooms list still opens it; everything is back when the row shows it, or when its level is switched on again.
Runs on the demo house: room_0_1 is the upper floor, a copy of it a little lower the ground floor."""
import json, sys
from run import run

JS = r"""async () => {
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const base = window.card;
  const card = Object.assign({}, base._config, {entities: [{entity: 'input_boolean.up', type3d: 'hide', object_id: 'room_0_1', hide: {state: 'on'}}], object_groups: []}); delete card.style; delete card.type; delete card.look; delete card.daylight;
  const hass = (state) => ({states: {'input_boolean.up': {entity_id: 'input_boolean.up', state, attributes: {}}}, language: 'en', themes: {}, config: {}, user: {}, callService() { return Promise.resolve(); }});
  const el = document.createElement('floor3dx-rooms-card');
  el.setConfig({card, rooms: [{id: 'up', name: 'Up', floors: ['room_0_1']}, {id: 'down', name: 'Down', floors: ['ground_floor']}], title: 'T', height: '600px', room_colors: 'no'});
  el.hass = hass('off');
  const d = document.createElement('div'); d.style.cssText = 'position:fixed;left:0;top:0;width:900px;height:600px;z-index:99'; document.body.appendChild(d); d.appendChild(el);
  await new Promise(r => { const t = setInterval(() => { if (el._slots[0]?.el?._modelready) { clearInterval(t); r(); } }, 100); }); await sleep(1000);
  const slot = el._slots[0], c = slot.el, up = c._scene.getObjectByName('room_0_1');
  up.geometry.computeBoundingBox(); const size = up.geometry.boundingBox.getSize(up.position.clone());
  const down = up.clone(); down.name = 'ground_floor'; down.position.y -= size.x * 0.02; up.parent.add(down); down.updateMatrixWorld(true);
  c._raycastinglevels.find((l) => (l || []).includes(up)).push(down); c._raycasting.push(down);
  slot.index = new slot.index.constructor(c._scene, el._config.rooms); el._placePins();
  const centre = slot.index.centre(el._config.rooms[1], c._scene), p = centre.clone().project(c._camera), R = c._renderer.domElement.getBoundingClientRect();
  const at = {clientX: R.left + (p.x + 1) / 2 * R.width, clientY: R.top + (1 - p.y) / 2 * R.height};
  const look = () => ({pinUp: !el.shadowRoot.querySelector('.pin[data-room=up]').hidden, pinDown: !el.shadowRoot.querySelector('.pin[data-room=down]').hidden,
    tap: el._roomAt(el._hits(at, slot), slot)?.id, furniture: el._roomAt([{object: {name: 'chair'}, point: centre}], slot)?.id, first: el._hits(at, slot)[0]?.object.name});
  const out = {shown: look()};
  el.hass = hass('on'); out.hidden = look(); // no wait: the pins follow in the same update
  // a real press on the canvas, all the way to the panel
  const canvas = c._renderer.domElement; canvas.setPointerCapture = canvas.releasePointerCapture = () => {}; for (const type of ['pointerdown', 'pointerup']) canvas.dispatchEvent(new PointerEvent(type, {...at, bubbles: true, composed: true, pointerType: 'touch'}));
  await sleep(300); out.pressed = el.shadowRoot.querySelector('.panel h3')?.textContent; el._select(null);
  el._select('up'); await sleep(300); out.panel = el.shadowRoot.querySelector('.panel h3')?.textContent; out.tint = slot.tints.filter((t) => t.room.id === 'up').some((t) => t.mesh.visible);
  el.hass = hass('off'); await sleep(100); out.tintBack = slot.tints.filter((t) => t.room.id === 'up').some((t) => t.mesh.visible); el._select(null); out.back = look();
  const level = up.parent; level.visible = false; el._placePins(); out.levelOff = look(); level.visible = true; el._placePins(); out.levelOn = look();
  d.remove();
  return out;
}"""

if __name__ == '__main__':
    results = {}
    result, errors = run(after=lambda page: results.update(page.evaluate(JS)), timeout_ms=400000)
    print(json.dumps(results))
    r = results; fails = 0
    def check(name, ok):
        global fails
        print(('PASS ' if ok else 'FAIL ') + name)
        if not ok: fails += 1
    g = lambda k: r.get(k, {})
    check('shown: both pins, a tap opens the upper room', g('shown').get('pinUp') and g('shown').get('pinDown') and g('shown').get('tap') == 'up')
    check('hidden: the upper pin is gone in the same update, the lower one stays', g('hidden').get('pinUp') is False and g('hidden').get('pinDown') is True)
    check('hidden: a tap goes through to the floor below', g('hidden').get('tap') == 'down' and g('hidden').get('first') == 'ground_floor')
    check('hidden: a press on the model opens the room below', r.get('pressed') == 'Down')
    check('hidden: a tap on furniture finds the room below', g('hidden').get('furniture') == 'down')
    check('hidden: the room still opens from the list, without a floating tint', r.get('panel') == 'Up' and r.get('tint') is False)
    check('shown again: the tint, the pin and the taps are back', r.get('tintBack') is True and r.get('back') == r.get('shown'))
    check('a level switched off hides its pins and takes no taps', g('levelOff').get('pinUp') is False and g('levelOff').get('pinDown') is False and g('levelOff').get('tap') not in ('up', 'down'))
    check('the level back on brings them back', r.get('levelOn') == r.get('shown'))
    check('no page errors', not errors)
    for e in errors[:5]: print('  error:', e[:300])
    sys.exit(1 if fails else 0)
