# HackWithAS · Ayush Sharma

Personal portfolio for Ayush Sharma. The website is built with semantic HTML, CSS and vanilla JavaScript, with no package installation or build step.

- **Live site:** [hackwithas.in](https://hackwithas.in/)
- **Content and metadata:** `index.html`
- **Design and responsive styles:** `style.css`
- **Theme preference, project filters, and WhatsApp drafts:** `script.js`

To preview locally from this directory:

```sh
python3 -m http.server 8000
```

Then open http://localhost:8000/. Projects, contact links, and navigation remain
accessible without JavaScript. The contact form opens a draft in WhatsApp and
provides a direct recovery link if a browser blocks the new tab. The link is
cleared on edit or reset; the website does not send or persist the message.
The theme follows device appearance until the visitor chooses light or dark.

## Offline regressions

```sh
python3 tests/test_project_cards.py
node --test tests/test_interactions.cjs
```

The JavaScript tests use synthetic DOM and navigation fixtures: they never open
WhatsApp or transmit a message. For optional real-browser layout checks, see
`tests/mobile_browser.py`.
