"""Stacking of the Rooms Card's overlay (2.19.7, PR #4): the selected room's pin is under the open panel, the
menus are over it and every button in them can be pressed, and a message is over it too, on a phone-width and
a wide card. Reads what is on top with elementFromPoint. Runs on the demo house."""
import json, sys
from run import run

JS = r"""async () => {
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const base = window.card;
  const card = Object.assign({}, base._config, {entities: [], object_groups: []}); delete card.style; delete card.type; delete card.look; delete card.daylight;
  const out = {};
  for (const w of [390, 900]) {
    const el = document.createElement('floor3dx-rooms-card');
    el.setConfig({card, rooms: [{id: 'a', name: 'Room A', floors: ['room_0_1'], entities: [{entity: 'light.a'}]}], title: 'T', height: '600px'});
    el.hass = {states: {'light.a': {state: 'off', attributes: {friendly_name: 'A'}}}, language: 'en', themes: {}, config: {}, user: {}, callService() { return Promise.resolve(); }};
    const d = document.createElement('div'); d.style.cssText = `position:fixed;left:0;top:0;width:${w}px;height:600px;z-index:99`; document.body.appendChild(d); d.appendChild(el);
    await new Promise(r => { const t = setInterval(() => { if (el._slots[0]?.el?._modelready) { clearInterval(t); r(); } }, 100); }); await sleep(1000);
    const S = el.shadowRoot, mid = (e) => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
    const top = (x, y) => { const e = S.elementFromPoint(x, y); return ['toast', 'pin', 'list', 'panel'].find((c) => e && e.closest('.' + c)) || null; };
    el._select('a'); await sleep(500);
    const o = {}, host = el.getBoundingClientRect(), [px, py] = mid(S.querySelector('.panel')), pin = S.querySelector('.pin');
    pin.hidden = false; pin.style.left = `${px - host.left}px`; pin.style.top = `${py - host.top}px`; o.pin = top(px, py);
    el._camMenu = true; el._request(); await sleep(400);
    const buttons = [...S.querySelectorAll('.list button')]; o.buttons = buttons.length; o.reachable = buttons.filter((b) => top(...mid(b)) === 'list').length;
    el._camMenu = false; el._showToast("Couldn't change A."); await sleep(400); o.toast = top(...mid(S.querySelector('.toast')));
    out[w] = o; d.remove();
  }
  return out;
}"""

if __name__ == '__main__':
    results = {}
    result, errors = run(after=lambda page: results.update(page.evaluate(JS)), timeout_ms=400000)
    print(json.dumps(results))
    fails = 0
    def check(name, ok):
        global fails
        print(('PASS ' if ok else 'FAIL ') + name)
        if not ok: fails += 1
    for w in ('390', '900'):
        r = results.get(w, {})
        check(f'{w}px: the panel is over the selected pin', r.get('pin') == 'panel')
        check(f'{w}px: every menu button can be pressed with the panel open', r.get('buttons', 0) > 0 and r.get('reachable') == r.get('buttons'))
        check(f'{w}px: a message is over the panel', r.get('toast') == 'toast')
    check('no page errors', not errors)
    for e in errors[:5]: print('  error:', e[:300])
    sys.exit(1 if fails else 0)
