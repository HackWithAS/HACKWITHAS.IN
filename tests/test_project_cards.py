"""Regression checks for the actual portfolio index.html project cards."""
import unittest
import json
import runpy
from html.parser import HTMLParser
from pathlib import Path
import sys

INDEX = Path(__file__).resolve().parents[1] / 'index.html'

class Portfolio(HTMLParser):
    def __init__(self):
        super().__init__()
        self.projects = {}
        self.current = None
        self.heading = False
        self.heading_text = ''
        self.ids = set()
        self.titles = []
        self.filter_labels = {}
        self.filter_key = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'button' and 'data-filter' in attrs:
            self.filter_key = attrs['data-filter']
            self.filter_labels[self.filter_key] = ''
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag == 'article' and 'project' in attrs.get('class', '').split():
            self.current = {'links': [], 'text': [], 'category': attrs.get('data-category')}
        if self.current is None:
            return
        if tag == 'h3':
            self.heading = True
            self.heading_text = ''
        if tag == 'a':
            self.current['links'].append(attrs)
    def handle_data(self, data):
        if self.filter_key is not None:
            self.filter_labels[self.filter_key] += data
        if self.current is not None:
            self.current['text'].append(data)
        if self.heading:
            self.heading_text += data
    def handle_endtag(self, tag):
        if tag == 'button':
            self.filter_key = None
        if tag == 'h3' and self.heading:
            self.heading = False
            self.current['title'] = self.heading_text.strip()
        if tag == 'article' and self.current is not None:
            self.titles.append(self.current['title'])
            self.projects[self.current['title']] = self.current
            self.current = None

class ProjectCardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = Portfolio()
        cls.page.feed(INDEX.read_text(encoding='utf-8'))
    def test_private_sources_offer_contact_instead_of_download(self):
        for name in ('RetailPulse', 'SentinelLog Lab', 'SENTRIX AI', 'PSC Biller'):
            with self.subTest(name=name):
                card = self.page.projects[name]
                self.assertEqual(len(card['links']), 1)
                self.assertEqual(card['links'][0]['href'], '#contact')
                self.assertIn('private', card['links'][0]['aria-label'].lower())
                self.assertNotIn('target', card['links'][0])
                self.assertIn('Private repository', ''.join(card['text']))
                self.assertIn('contact', self.page.ids)
    def test_public_project_links_are_preserved(self):
        expected = {
            'PS Construction': 'https://psconstructiongurugram.vercel.app/',
            '31AI': 'https://31ai.vercel.app/',
            'Rain Prediction Model': 'https://github.com/HackWithAS/RPM-IIOT-4',
            'Credit Card Fraud Risk Analysis': 'https://github.com/HackWithAS/CCFRA-IIOT-3',
            'Employee Payroll Management System': 'https://github.com/HackWithAS/EPMS-PYTHON',
            'AI Research Travel Agent': 'https://github.com/HackWithAS/AI-Research-Travel-Agent',
            'HackWithAS Portfolio': 'https://github.com/HackWithAS/HACKWITHAS.IN',
        }
        for name, url in expected.items():
            with self.subTest(name=name):
                attrs = self.page.projects[name]['links'][0]
                self.assertEqual(attrs['href'], url)
                self.assertIn('noopener', attrs.get('rel', ''))
    def test_project_cards_match_public_source_and_prototype_scope(self):
        # Compare the user-visible card, not the repository's ambiguous name.
        # RPM main: app.py predicts rainfall; CCFRA 3rd-Sem: dashboard.pbix
        # and README identify credit-card fraud analysis; Travel Agent main:
        # the actual notebook invokes Pdf2Parquet, not itinerary generation.
        cards = self.page.projects.values()
        expected = (
            ('https://github.com/HackWithAS/RPM-IIOT-4', 'Rain Prediction Model', 'ai',
             ('rainfall', 'Flask', 'scikit-learn'), ('rotational speed', 'Arduino')),
            ('https://github.com/HackWithAS/CCFRA-IIOT-3', 'Credit Card Fraud Risk Analysis', 'analytics',
             ('fraud', 'Power BI', 'DAX'), ('industrial process control', 'Sensors')),
            ('https://github.com/HackWithAS/AI-Research-Travel-Agent', 'AI Research Travel Agent', 'ai',
             ('PDF-to-Parquet', 'Data Prep Kit', 'not a deployed research agent'), ('itinerary planning',)),
        )
        for url, title, category, included, excluded in expected:
            with self.subTest(url=url):
                card, = [card for card in cards if any(link.get('href') == url for link in card['links'])]
                content = ' '.join(card['text'])
                self.assertEqual(card['title'], title)
                self.assertEqual(card['category'], category)
                for term in included:
                    self.assertIn(term, content)
                for term in excluded:
                    self.assertNotIn(term, content)
                self.assertIn(title, card['links'][0]['aria-label'])
        construction = ' '.join(self.page.projects['PS Construction']['text'])
        self.assertIn('staged labour portal', construction)
        self.assertIn('not yet live', construction)

    def test_new_private_projects_are_distinguished_from_live_products(self):
        expected = {
            'SENTRIX AI': ('security', ('Offline-first', 'local rules', 'fictional examples',
                                       'not a verified fraud or malware detector')),
            'PSC Biller': ('software', ('Offline Android', 'measurement bills', 'SQLite',
                                       'PDF output', 'device migration', 'release testing remain pending')),
        }
        for title, (category, terms) in expected.items():
            with self.subTest(project=title):
                self.assertEqual(self.page.titles.count(title), 1)
                card = self.page.projects[title]
                self.assertEqual(card['category'], category)
                for term in terms:
                    self.assertIn(term, ' '.join(card['text']))
                self.assertEqual([link['href'] for link in card['links']], ['#contact'])
        self.assertEqual(len(self.page.titles), 15)
        self.assertEqual(len(self.page.titles), len(set(self.page.titles)))

    def test_railsplit_public_planner_link_and_manual_scope(self):
        self.assertEqual(self.page.titles.count('RailSplit'), 1)
        card = self.page.projects['RailSplit']
        self.assertEqual(card['category'], 'web')
        self.assertEqual(len(card['links']), 1)
        attrs = card['links'][0]
        self.assertEqual(attrs['href'], 'https://railsplit-hackwithas.coyporpoise128.chatgpt.site')
        self.assertEqual(attrs.get('target'), '_blank')
        self.assertIn('noopener', attrs.get('rel', '').split())
        self.assertIn('RailSplit planner', attrs.get('aria-label', ''))
        content = ' '.join(card['text'])
        for term in ('same train', 'manually checked seat availability', 'no live inventory',
                     'ticket holds or booking'):
            self.assertIn(term, content)

    def test_software_filter_label_covers_python_and_android(self):
        self.assertEqual(self.page.filter_labels['software'].strip(), 'Software')
        self.assertEqual(
            {name for name, card in self.page.projects.items() if card['category'] == 'software'},
            {'Employee Payroll Management System', 'PSC Biller'},
        )

    def test_payroll_stack_matches_repository_readme(self):
        content = ' '.join(self.page.projects['Employee Payroll Management System']['text'])
        for term in ('Streamlit', 'MySQL', 'attendance', 'salary'):
            self.assertIn(term, content)
        self.assertNotIn('File I/O', content)
        self.assertNotIn('command-line', content)

    def test_cunnact_card_offers_web_app_in_web_filter(self):
        self.assertEqual(self.page.titles.count('CUNNACT'), 1)
        card = self.page.projects['CUNNACT']
        self.assertEqual(card['category'], 'web')
        self.assertEqual(len(card['links']), 1)
        attrs = card['links'][0]
        self.assertEqual(attrs['href'], 'https://cunnact.vercel.app/')
        self.assertIn('noopener', attrs.get('rel', '').split())
        self.assertIn('web app', attrs['aria-label'].lower())
        content = ' '.join(card['text'])
        for term in ('Android app', 'HTML', 'CSS', 'JavaScript', 'Firebase', 'Capacitor'):
            self.assertIn(term, content)

class CodingProfileTests(unittest.TestCase):
    def test_verified_profiles_are_accessible_and_linked_in_metadata(self):
        class ContactLinks(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = {}
                self.link = None
                self.in_metadata = False
                self.metadata = []
                self.in_contact = False
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == 'section' and attrs.get('id') == 'contact':
                    self.in_contact = True
                if tag == 'script' and attrs.get('type') == 'application/ld+json':
                    self.in_metadata = True
                if tag == 'a' and self.in_contact:
                    self.link = [attrs, '']
                    self.links.setdefault(attrs.get('href'), []).append(self.link)
            def handle_data(self, data):
                if self.link is not None:
                    self.link[1] += data
                if self.in_metadata:
                    self.metadata.append(data)
            def handle_endtag(self, tag):
                if tag == 'a':
                    self.link = None
                if tag == 'script':
                    self.in_metadata = False
                if tag == 'section':
                    self.in_contact = False

        page = ContactLinks()
        page.feed(INDEX.read_text(encoding='utf-8'))
        same_as = json.loads(''.join(page.metadata))['mainEntity']['sameAs']
        expected = {
            'https://www.geeksforgeeks.org/profile/hackwithas': 'GeeksforGeeks',
            'https://leetcode.com/u/hackwithas/': 'LeetCode',
        }
        for url, name in expected.items():
            with self.subTest(profile=name):
                self.assertEqual(len(page.links.get(url, [])), 1)
                attrs, label = page.links[url][0]
                self.assertIn(name, label)
                self.assertIn(name, attrs.get('aria-label', ''))
                self.assertIn('new tab', attrs.get('aria-label', ''))
                self.assertEqual(attrs.get('target'), '_blank')
                self.assertIn('noopener', attrs.get('rel', '').split())
                self.assertEqual(same_as.count(url), 1)
        for url in page.links:
            self.assertNotIn('hackerrank.com', url or '')
            self.assertNotIn('stackoverflow.com', url or '')


class ResumeLinkTests(unittest.TestCase):
    def test_resume_requests_do_not_link_to_an_unapproved_file(self):
        class ResumeLinks(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []
                self.active = None
                self.ids = set()
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if attrs.get('id'):
                    self.ids.add(attrs['id'])
                if tag == 'a':
                    self.active = [attrs, '']
            def handle_data(self, data):
                if self.active is not None:
                    self.active[1] += data
            def handle_endtag(self, tag):
                if tag == 'a' and self.active is not None:
                    self.links.append(self.active)
                    self.active = None
        page = ResumeLinks()
        html = INDEX.read_text(encoding='utf-8')
        page.feed(html)
        resume_links = [(attrs, label) for attrs, label in page.links if 'résumé' in label.lower()]
        self.assertEqual(len(resume_links), 2)
        self.assertIn('contact', page.ids)
        for attrs, label in resume_links:
            with self.subTest(label=label):
                self.assertEqual(attrs['href'], '#contact')
                self.assertNotIn('target', attrs)
                self.assertIn('request', (attrs.get('aria-label', '') + label).lower())
        self.assertTrue(all('drive.google.com/file/' not in attrs.get('href', '') for attrs, _ in resume_links))
        self.assertIn('email me to request my current résumé', html)


class DiscoveryCompatibilityTests(unittest.TestCase):
    def test_import_keeps_runner_arguments_and_default_fixture(self):
        original = sys.argv
        for arguments in (['unittest', 'discover', '-s', 'tests'],
                          ['runner', 'other.html', '-v']):
            with self.subTest(arguments=arguments):
                try:
                    sys.argv = arguments.copy()
                    imported = runpy.run_path(__file__)
                    self.assertEqual(sys.argv, arguments)
                    self.assertEqual(imported['INDEX'], Path(__file__).resolve().parents[1] / 'index.html')
                finally:
                    sys.argv = original


if __name__ == '__main__':
    # The optional legacy HTML fixture belongs only to direct script use.
    # Importing this module under unittest discovery must not read or mutate
    # the test runner's arguments. Leave unittest flags and test names alone.
    if len(sys.argv) > 1 and not sys.argv[1].startswith('-') and Path(sys.argv[1]).suffix.lower() in {'.html', '.htm'}:
        INDEX = Path(sys.argv.pop(1))
    unittest.main()
