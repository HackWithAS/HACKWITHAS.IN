"""Regression checks for the actual portfolio index.html project cards."""
import unittest
import json
from html.parser import HTMLParser
from pathlib import Path
import sys

INDEX = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'index.html'
if len(sys.argv) > 1:
    del sys.argv[1]

class Portfolio(HTMLParser):
    def __init__(self):
        super().__init__()
        self.projects = {}
        self.current = None
        self.heading = False
        self.heading_text = ''
        self.ids = set()
        self.titles = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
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
        if self.current is not None:
            self.current['text'].append(data)
        if self.heading:
            self.heading_text += data
    def handle_endtag(self, tag):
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
        for name in ('RetailPulse', 'SentinelLog Lab'):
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
            'RPM Monitoring System': 'https://github.com/HackWithAS/RPM-IIOT-4',
            'CCFRA Automation System': 'https://github.com/HackWithAS/CCFRA-IIOT-3',
            'Employee Payroll Management System': 'https://github.com/HackWithAS/EPMS-PYTHON',
            'AI Research Travel Agent': 'https://github.com/HackWithAS/AI-Research-Travel-Agent',
            'HackWithAS Portfolio': 'https://github.com/HackWithAS/HACKWITHAS.IN',
        }
        for name, url in expected.items():
            with self.subTest(name=name):
                attrs = self.page.projects[name]['links'][0]
                self.assertEqual(attrs['href'], url)
                self.assertIn('noopener', attrs.get('rel', ''))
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


if __name__ == '__main__':
    unittest.main()
