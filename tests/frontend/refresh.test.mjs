// When the card writes to the page — run:
//   node tests/frontend/refresh.test.mjs
//
// Home Assistant hands a new `hass` to every card with each state change of any
// entity. A card that rebuilds its <ha-card> then has no height for a moment,
// and the dashboard can jump back to the top. So: the <ha-card> is made once,
// and its content is written only when it differs.

import assert from "node:assert/strict";

const defined = {};
class ElementShim {
  attachShadow() {
    const root = { frames: 0, writes: 0, css: 0, clicks: [] };
    let html = "";
    const body = { get innerHTML() { return html; }, set innerHTML(v) { html = v; root.writes += 1; } };
    const style = { set textContent(v) { root.css += 1; } };
    root.querySelector = (sel) => ({ style, "ha-card": body })[sel] || null;
    root.addEventListener = (name, fn) => root.clicks.push(fn);
    Object.defineProperty(root, "innerHTML", { get: () => html, set: () => { root.frames += 1; } });
    return (this.shadowRoot = root);
  }
  dispatchEvent(ev) { (this.events = this.events || []).push(ev); }
}
globalThis.HTMLElement = ElementShim;
globalThis.customElements = { define: (name, cls) => (defined[name] = cls), get: (name) => defined[name] };
globalThis.window = globalThis;
globalThis.document = { createElement: () => ({}), querySelector: () => null };

await import("../../custom_components/swiss_lottery/frontend/swiss-lottery-card.js");

const ID = "sensor.swiss_lottery_swiss_lotto_numbers";
const state = (more = {}) => ({ state: "x", attributes: { game_name: "Swiss Lotto", numbers: [1, 2, 3], ...more } });
const hassWith = (own, extra = {}) => ({ language: "en", states: { ...(own ? { [ID]: own } : {}), ...extra } });

const card = new defined["swiss-lottery-card"]();
card.setConfig({ entity: ID });
const own = state();
card.hass = hassWith(own);
const root = card.shadowRoot;
assert.equal(root.frames, 1);
assert.equal(root.writes, 1);
assert.ok(root.innerHTML.includes(">3<"));

// Another entity changes: nothing is written.
for (let i = 0; i < 5; i++) card.hass = hassWith(own, { "sensor.other": { state: String(i), attributes: {} } });
assert.equal(root.writes, 1, "another entity's change writes nothing");

// Its own entity changes: the content is written, the frame stays.
card.hass = hassWith(state({ numbers: [4, 5, 42] }));
assert.equal(root.writes, 2, "its own change is shown");
assert.ok(root.innerHTML.includes(">42<"));

// The entity is gone and comes back.
card.hass = hassWith(null);
assert.equal(root.writes, 3);
card.hass = hassWith(own);
assert.equal(root.writes, 4);
assert.ok(root.innerHTML.includes(">3<"));
assert.equal(root.frames, 1, "still the same frame");
console.log("refresh: ok");
