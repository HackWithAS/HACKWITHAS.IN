'use strict';

const theme = document.querySelector('#theme');
const mode = matchMedia('(prefers-color-scheme: dark)');
function showTheme(value) {
  document.documentElement.dataset.theme = value;
  theme.setAttribute('aria-pressed', String(value === 'dark'));
}
let savedTheme;
try { savedTheme = localStorage.getItem('hackwithas-theme'); } catch { /* Keep site usable when storage is blocked. */ }
let themePreference = savedTheme === 'dark' || savedTheme === 'light' ? savedTheme : null;
let sessionOnlyChoice = false;
function followSystemTheme() {
  if (themePreference === null) showTheme(mode.matches ? 'dark' : 'light');
}
if (themePreference !== null) showTheme(themePreference);
else followSystemTheme();
// With no explicit choice, keep following device appearance while the page is open.
if (typeof mode.addEventListener === 'function') mode.addEventListener('change', followSystemTheme);
else if (typeof mode.addListener === 'function') mode.addListener(followSystemTheme);
// Synchronize explicit choices between tabs, or follow the system again
// if the stored preference is removed. Read current storage instead of a
// queued event value, which may be stale after rapid changes.
window.addEventListener('storage', event => {
  if (event.key !== 'hackwithas-theme' && event.key !== null) return;
  try {
    if (event.storageArea !== localStorage) return;
    const value = localStorage.getItem('hackwithas-theme');
    sessionOnlyChoice = false;
    applyStoredTheme(value);
  } catch { /* Keep the current session preference when storage is blocked. */ }
});
function applyStoredTheme(value) {
  themePreference = value === 'dark' || value === 'light' ? value : null;
  if (themePreference !== null) showTheme(themePreference);
  else followSystemTheme();
}
function resumeTheme() {
  // A suspended tab may miss storage and media-query changes; retain an
  // explicit local-only choice if saving it failed.
  if (sessionOnlyChoice) return;
  try { applyStoredTheme(localStorage.getItem('hackwithas-theme')); }
  catch { followSystemTheme(); }
}
theme.hidden = false;
theme.addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  themePreference = next;
  showTheme(next);
  try { localStorage.setItem('hackwithas-theme', next); sessionOnlyChoice = false; } catch { sessionOnlyChoice = true; }
});

const filterBar = document.querySelector('#filters');
const filters = [...filterBar.querySelectorAll('button')];
const projects = [...document.querySelectorAll('.project')];
filterBar.hidden = false;
filterBar.addEventListener('click', event => {
  const button = event.target.closest('button[data-filter]');
  if (!button) return;
  filters.forEach(filter => filter.setAttribute('aria-pressed', String(filter === button)));
  let count = 0;
  projects.forEach(project => {
    project.hidden = button.dataset.filter !== 'all' && project.dataset.category !== button.dataset.filter;
    if (!project.hidden) count++;
  });
  document.querySelector('#filter-status').textContent = count + (count === 1 ? ' project shown' : ' projects shown');
});

const form = document.querySelector('#contact-form');
const draftRecovery = document.querySelector('#draft-recovery');
const draftLink = document.querySelector('#draft-link');
const draftFields = ['name', 'email', 'message'];
let draftSnapshot = null;
function clearDraftRecovery() {
  draftSnapshot = null;
  if (draftRecovery) draftRecovery.hidden = true;
  if (draftLink) draftLink.removeAttribute('href');
}
// Autofill or browser restoration can change fields without input events.
// Do not open a fallback URL containing an older message in that case.
draftLink?.addEventListener('click', event => {
  const current = new FormData(form);
  if (!draftSnapshot || draftFields.some((field, index) => current.get(field) !== draftSnapshot[index])) {
    event.preventDefault();
    clearDraftRecovery();
  }
});
form.addEventListener('input', event => {
  if (typeof event.target.setCustomValidity === 'function') event.target.setCustomValidity('');
  clearDraftRecovery();
});
form.addEventListener('reset', () => {
  // Resetting a form doesn't reset the browser's custom validation errors.
  for (const field of ['name', 'email', 'message']) {
    const input = form.elements[field];
    if (input && typeof input.setCustomValidity === 'function') input.setCustomValidity('');
  }
  clearDraftRecovery();
});
// Back/forward cache can restore a temporary URL containing a prior message.
window.addEventListener('pageshow', event => {
  resumeTheme();
  if (event.persisted) clearDraftRecovery();
});
form.addEventListener('submit', event => {
  event.preventDefault();
  clearDraftRecovery();
  const values = new FormData(form);
  const fields = draftFields;
  const limits = [100, 254, 1500];
  const inputs = fields.map(field => values.get(field));
  const normalized = inputs.map(value => typeof value === 'string' ? value.trim() : '');
  // Missing or stale form fields must not become the string "null" in a draft.
  const invalid = normalized.findIndex((value, index) => !value || inputs[index].length > limits[index]);
  if (invalid !== -1) {
    const input = form.elements[fields[invalid]];
    if (input && typeof input.setCustomValidity === 'function') {
      input.setCustomValidity(normalized[invalid] ? 'This field is too long.' : 'Please complete this field.');
    }
    form.reportValidity();
    return;
  }
  const [name, email, message] = normalized;
  const url = new URL(document.querySelector('#whatsapp').href);
  url.searchParams.set('text', 'Hi Ayush!\n\nName: ' + name + '\nEmail: ' + email + '\n\n' + message);
  // A browser may block the new tab and noopener deliberately returns null,
  // so always offer the same draft as an explicit, non-popup navigation.
  if (draftRecovery && draftLink) {
    draftSnapshot = inputs.slice();
    draftLink.href = url.href;
    draftRecovery.hidden = false;
  }
  try { window.open(url.href, '_blank', 'noopener,noreferrer'); } catch { /* The recovery link remains usable. */ }
});
form.hidden = false;
