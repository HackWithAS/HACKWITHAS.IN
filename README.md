# HackWithAS · Ayush Sharma

Personal portfolio for Ayush Sharma. The website is built with semantic HTML, CSS and vanilla JavaScript, with no package installation or build step.

- **Live site:** [hackwithas.in](https://hackwithas.in/)
- **Content and metadata:** `index.html`
- **Design and responsive styles:** `style.css`
- **Theme preference, project filters, and WhatsApp drafts:** `script.js`

## Local preview

To preview locally, use Python 3 from the repository directory (the page needs no build step):

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open http://localhost:8000/. Projects, contact links, and navigation remain
accessible without JavaScript. The contact form opens a draft in WhatsApp and
provides a direct recovery link if a browser blocks the new tab. The link is
cleared on edit, reset or restoration from the browser's back-forward cache;
the website does not send or persist the message. Missing or oversized form
values are rejected before a draft is created.
The theme follows device appearance until the visitor chooses light or dark.
Open tabs synchronize changes to that saved preference, including returning
to the device appearance when the preference is cleared.

## Project and contact content

- Résumé links lead to the contact section until a current file has been reviewed and approved; no unapproved résumé is offered for download.

- Public project source links and live demos are maintained in [index.html](index.html). Private sources use a contact link rather than implying a publicly accessible download. Project categories drive the filter buttons; the complete list remains visible without JavaScript.
- Review the sitemap and page metadata when adding public project links. A link card is not evidence of a production release or an external site's current availability.
- Use fictional details in the contact form while testing. Opening the draft hands the entered text to WhatsApp; the portfolio itself does not store or submit the message. Do not send test messages to the owner.

## Offline regressions

```sh
python3 tests/test_project_cards.py
python3 tests/test_control_contrast.py
node --test tests/test_interactions.cjs
```

The [Python project-card checks](tests/test_project_cards.py) validate links, project metadata and private-source contact behavior. The [control contrast checks](tests/test_control_contrast.py) validate interactive border colors against the surrounding CSS background, including the no-JavaScript dark preset. These are static color calculations, not a complete visual accessibility audit. The [JavaScript tests](tests/test_interactions.cjs) use synthetic DOM and navigation fixtures: they never open WhatsApp or transmit a message.

For the optional [browser layout checks](tests/mobile_browser.py), install Python Playwright and point `CHROME` at a local Chromium executable:

```sh
python3 -m pip install playwright
CHROME=/path/to/chromium python3 tests/mobile_browser.py
```

These checks block external HTTP/HTTPS requests and exercise 320, 360, 390, 414, 620 and 1024px layouts and the project filter. A passing offline check does not verify deployed metadata, search ranking or behavior on physical devices.
