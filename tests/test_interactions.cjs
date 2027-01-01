'use strict';

const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const source = readFileSync(path.join(__dirname, '..', 'script.js'), 'utf8');
const html = readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');

function element(options = {}) {
  const attrs = new Map();
  const handlers = new Map();
  return {
    hidden: false,
    attrs,
    addEventListener(type, handler) { handlers.set(type, handler); },
    fire(type, event = {}) { handlers.get(type)?.(event); },
    setAttribute(name, value) { attrs.set(name, value); },
    removeAttribute(name) { attrs.delete(name); delete this[name]; },
    setCustomValidity(message) { this.customValidity = message; },
    ...options,
  };
}

function mount(options = {}) {
  const storageWrites = [];
  const pageEvents = new Map();
  const opens = [];
  const systemListeners = [];
  const htmlElement = { dataset: {} };
  const media = { matches: !!options.dark };
  if (options.legacyMedia) media.addListener = listener => systemListeners.push(listener);
  else media.addEventListener = (type, listener) => {
    if (type === 'change') systemListeners.push(listener);
  };
  const theme = element({ hidden: true });
  const button = name => {
    const el = element({ dataset: { filter: name } });
    el.closest = selector => selector === 'button[data-filter]' ? el : null;
    return el;
  };
  const filters = [button('all'), button('web')];
  const filterBar = element({ hidden: true, querySelectorAll: () => filters });
  const projects = ['web', 'ai', 'web'].map(category => element({ dataset: { category } }));
  const status = element();
  const fields = Object.fromEntries(['name', 'email', 'message'].map(name => [name, element()]));
  const form = element({
    hidden: true,
    elements: fields,
    data: {},
    reports: 0,
    reportValidity() { this.reports++; },
  });
  const recovery = element({ hidden: true });
  const draft = element();
  const nodes = {
    '#theme': theme,
    '#filters': filterBar,
    '#filter-status': status,
    '#contact-form': form,
    '#whatsapp': { href: 'https://wa.me/1234567890' }, // fictional test contact; never navigated
    '#draft-recovery': recovery,
    '#draft-link': draft,
  };
  let stored = options.saved ?? null;
  const storage = {
    getItem() {
      if (options.blockStorage) throw Error('storage blocked');
      return stored;
    },
    setItem(key, value) {
      if (options.blockStorage || options.blockWrite) throw Error('storage blocked');
      stored = value;
      storageWrites.push([key, value]);
    },
  };
  vm.runInNewContext(source, {
    document: {
      documentElement: htmlElement,
      querySelector: selector => options.legacyMarkup && selector.startsWith('#draft-') ? null : nodes[selector],
      querySelectorAll: selector => selector === '.project' ? projects : [],
    },
    matchMedia: () => media,
    localStorage: storage,
    FormData: class { constructor(form) { this.data = form.data; } get(key) { return this.data[key] ?? null; } },
    URL,
    window: {
      addEventListener(type, listener) { pageEvents.set(type, listener); },
      open(...args) {
        opens.push(args);
        if (options.blockPopup === 'throw') throw Error('navigation blocked');
        return null; // no successful handle with noopener, or popup blocked
      },
    },
  });
  return {
    theme, htmlElement, storageWrites, filters, filterBar, projects, status, form, recovery, draft, opens,
    switchSystem(dark) {
      media.matches = dark;
      systemListeners.forEach(listener => listener({ matches: dark }));
    },
    pickTheme() { theme.fire('click'); },
    changeStorage(value, key = 'hackwithas-theme', local = true) {
      if (local && (key === 'hackwithas-theme' || key === null)) stored = value;
      pageEvents.get('storage')?.({ key, newValue: value, storageArea: local ? storage : {} });
    },
    silentStorage(value) { stored=value; },
    silentSystem(dark) { media.matches=dark; },
    restorePage(persisted) { pageEvents.get('pageshow')?.({ persisted }); },
    submit(data) {
      form.data = data;
      let prevented = false;
      form.fire('submit', { preventDefault: () => { prevented = true; } });
      assert.equal(prevented, true);
    },
  };
}

function expectTheme(page, value) {
  assert.equal(page.htmlElement.dataset.theme, value);
  assert.equal(page.theme.attrs.get('aria-pressed'), String(value === 'dark'));
  assert.equal(page.theme.hidden, false);
}

test('default theme follows system changes without saving a preference', () => {
  for (const saved of [undefined, 'invalid']) {
    const page = mount({ saved });
    expectTheme(page, 'light');
    page.switchSystem(true);
    expectTheme(page, 'dark');
    page.switchSystem(false);
    expectTheme(page, 'light');
    assert.deepEqual(page.storageWrites, []);
  }
});

test('explicit theme remains stable through system changes', () => {
  const page = mount({ dark: true, saved: 'light' });
  expectTheme(page, 'light');
  page.switchSystem(false);
  page.switchSystem(true);
  expectTheme(page, 'light');
  page.pickTheme();
  expectTheme(page, 'dark');
  page.switchSystem(false);
  expectTheme(page, 'dark');
  assert.deepEqual(page.storageWrites, [['hackwithas-theme', 'dark']]);
});

test('theme updates from other tabs and returns to the device after clearing', () => {
  const page = mount({ dark: false });
  page.changeStorage('dark');
  expectTheme(page, 'dark');
  page.switchSystem(false);
  expectTheme(page, 'dark');
  page.changeStorage(null);
  expectTheme(page, 'light');
  page.switchSystem(true);
  expectTheme(page, 'dark');
  page.changeStorage('light');
  expectTheme(page, 'light');
  page.changeStorage(null, null);
  expectTheme(page, 'dark');
  assert.deepEqual(page.storageWrites, []);
});

test('unrelated storage changes do not alter current theme', () => {
  const page = mount({ saved: 'dark' });
  page.changeStorage('light', 'unrelated');
  page.changeStorage('light', 'hackwithas-theme', false);
  expectTheme(page, 'dark');
});

test('blocked storage and legacy media listener preserve session choice', () => {
  const page = mount({ dark: true, blockStorage: true, legacyMedia: true });
  expectTheme(page, 'dark');
  page.switchSystem(false);
  expectTheme(page, 'light');
  page.pickTheme();
  expectTheme(page, 'dark');
  page.switchSystem(true);
  page.switchSystem(false);
  expectTheme(page, 'dark');
  assert.deepEqual(page.storageWrites, []);
});

test('project filter preserves visible-card count and pressed state', () => {
  const page = mount();
  assert.equal(page.filterBar.hidden, false);
  page.filterBar.fire('click', { target: page.filters[1] });
  assert.deepEqual(page.projects.map(project => project.hidden), [false, true, false]);
  assert.equal(page.status.textContent, '2 projects shown');
  assert.equal(page.filters[1].attrs.get('aria-pressed'), 'true');
  page.filterBar.fire('click', { target: page.filters[0] });
  assert.equal(page.status.textContent, '3 projects shown');
  assert.ok(page.projects.every(project => !project.hidden));
});

test('valid WhatsApp draft leaves a direct link even if a popup is blocked', () => {
  for (const blockPopup of [true, 'throw']) {
    const page = mount({ blockPopup });
    assert.equal(page.form.hidden, false);
    assert.equal(page.recovery.hidden, true);
    page.submit({ name: ' S. Test ', email: 'sample@example.invalid', message: ' Hello & नमस्ते! ' });
    assert.equal(page.opens.length, 1);
    assert.equal(page.opens[0][1], '_blank');
    assert.equal(page.opens[0][2], 'noopener,noreferrer');
    const url = new URL(page.opens[0][0]);
    assert.equal(url.origin, 'https://wa.me');
    assert.equal(url.searchParams.get('text'), 'Hi Ayush!\n\nName: S. Test\nEmail: sample@example.invalid\n\nHello & नमस्ते!');
    assert.equal(page.recovery.hidden, false);
    assert.equal(page.draft.href, url.href);
  }
});

test('editing, resetting or invalid data removes the stale fallback URL', () => {
  const page = mount();
  const data = { name: 'Example', email: 'sample@example.invalid', message: 'Test' };
  page.submit(data);
  assert.equal(page.recovery.hidden, false);
  page.form.fire('input', { target: page.form.elements.message });
  assert.equal(page.recovery.hidden, true);
  assert.equal(page.draft.href, undefined);
  page.submit(data);
  page.form.fire('reset');
  assert.equal(page.recovery.hidden, true);
  assert.equal(page.draft.href, undefined);
  page.submit({ ...data, message: '   ' });
  assert.equal(page.opens.length, 2);
  assert.equal(page.form.reports, 1);
  assert.equal(page.form.elements.message.customValidity, 'Please complete this field.');
  assert.equal(page.recovery.hidden, true);
  assert.equal(page.draft.href, undefined);
});

test('new script remains usable if cached older HTML lacks recovery elements', () => {
  const page = mount({ legacyMarkup: true });
  page.form.fire('input', { target: page.form.elements.name });
  page.submit({ name: 'Example', email: 'sample@example.invalid', message: 'Test' });
  assert.equal(page.opens.length, 1);
  assert.equal(page.recovery.hidden, true);
  assert.equal(page.draft.href, undefined);
});

test('fallback markup has a hidden live-region message and no prefilled URL', () => {
  assert.ok(/<div role="status">\s*<p id="draft-recovery" hidden>/.test(html), "hidden recovery must sit in an existing status region");
  assert.ok(/<a id="draft-link" rel="noreferrer">open the draft in this tab<\/a>/.test(html), "draft link must have no URL until submission");
});

test('missing or nontext values and oversized fields never become a WhatsApp draft', () => {
  const data = { name: 'Example', email: 'sample@example.invalid', message: 'Test' };
  for (const invalid of [
    { ...data, name: null }, { ...data, email: undefined }, { ...data, message: {} },
    { ...data, name: 'a'.repeat(101) }, { ...data, email: 'a'.repeat(255) }, { ...data, message: 'a'.repeat(1501) },
  ]) {
    const page = mount();
    page.submit(invalid);
    assert.equal(page.opens.length, 0);
    assert.equal(page.form.reports, 1);
    assert.equal(page.recovery.hidden, true);
    assert.equal(page.draft.href, undefined);
  }
  const page = mount();
  page.submit({ ...data, name: 'a'.repeat(100), message: 'a'.repeat(1500) });
  assert.equal(page.opens.length, 1);
});

test('reset clears custom validation errors from each field', () => {
  const page = mount();
  for (const field of Object.values(page.form.elements)) field.setCustomValidity('Previous error');
  page.form.fire('reset');
  assert.ok(Object.values(page.form.elements).every(field => field.customValidity === ''));
});

test('back-forward cache restore hides the old personal draft URL', () => {
  const page = mount();
  page.submit({ name: 'Example', email: 'sample@example.invalid', message: 'Test' });
  page.restorePage(false);
  assert.equal(page.recovery.hidden, false);
  page.restorePage(true);
  assert.equal(page.recovery.hidden, true);
  assert.equal(page.draft.href, undefined);
  assert.equal(page.opens.length, 1);
});

test('fallback link refuses a silently replaced form draft before navigation', () => {
  const page = mount();
  const data={name:'Fictional sender',email:'sample@example.invalid',message:'first message'};
  page.submit(data);
  let prevented=false;
  page.draft.fire('click',{preventDefault(){prevented=true}});
  assert.equal(prevented,false,'exact matching draft remains usable');
  page.form.data={...data,message:'replacement without input event'};
  page.draft.fire('click',{preventDefault(){prevented=true}});
  assert.equal(prevented,true);
  assert.equal(page.recovery.hidden,true);
  assert.equal(page.draft.href,undefined);
  assert.equal(page.opens.length,1,'never automatically opens a replacement draft');
});


test('restored history reconciles theme with silently changed storage and system',()=>{
  const page=mount({saved:'light'});
  page.silentStorage('dark');page.restorePage(true);expectTheme(page,'dark');
  page.silentStorage(null);page.silentSystem(false);page.restorePage(true);expectTheme(page,'light');
  page.silentSystem(true);page.restorePage(true);expectTheme(page,'dark');
  assert.deepEqual(page.storageWrites,[]);
});
test('history restore does not undo an explicit session-only choice after failed write',()=>{
  const page=mount({saved:'light',blockWrite:true});
  page.pickTheme();expectTheme(page,'dark');
  page.restorePage(true);expectTheme(page,'dark');
  page.changeStorage('light');expectTheme(page,'light');
  assert.deepEqual(page.storageWrites,[]);
});
