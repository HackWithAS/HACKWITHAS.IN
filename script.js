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
function followSystemTheme() {
  if (themePreference === null) showTheme(mode.matches ? 'dark' : 'light');
}
if (themePreference !== null) showTheme(themePreference);
else followSystemTheme();
// With no explicit choice, keep following device appearance while the page is open.
if (typeof mode.addEventListener === 'function') mode.addEventListener('change', followSystemTheme);
else if (typeof mode.addListener === 'function') mode.addListener(followSystemTheme);
theme.hidden = false;
theme.addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  themePreference = next;
  showTheme(next);
  try { localStorage.setItem('hackwithas-theme', next); } catch { /* Session-only preference. */ }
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
function clearDraftRecovery() {
  if (draftRecovery) draftRecovery.hidden = true;
  if (draftLink) draftLink.removeAttribute('href');
}
form.addEventListener('input', event => {
  if (typeof event.target.setCustomValidity === 'function') event.target.setCustomValidity('');
  clearDraftRecovery();
});
form.addEventListener('reset', clearDraftRecovery);
form.addEventListener('submit', event => {
  event.preventDefault();
  clearDraftRecovery();
  const values = new FormData(form);
  const fields = ['name', 'email', 'message'];
  const [name, email, message] = fields.map(field => String(values.get(field)).trim());
  const missing = [name, email, message].findIndex(value => !value);
  if (missing !== -1) {
    form.elements[fields[missing]].setCustomValidity('Please complete this field.');
    form.reportValidity();
    return;
  }
  const url = new URL(document.querySelector('#whatsapp').href);
  url.searchParams.set('text', 'Hi Ayush!\n\nName: ' + name + '\nEmail: ' + email + '\n\n' + message);
  // A browser may block the new tab and noopener deliberately returns null,
  // so always offer the same draft as an explicit, non-popup navigation.
  if (draftRecovery && draftLink) {
    draftLink.href = url.href;
    draftRecovery.hidden = false;
  }
  try { window.open(url.href, '_blank', 'noopener,noreferrer'); } catch { /* The recovery link remains usable. */ }
});
form.hidden = false;
