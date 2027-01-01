"""Keep the cover local to the homepage when builders copy its shell."""
import re
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edition


class EditionTests(unittest.TestCase):
    def test_copied_shell_keeps_navigation_without_home_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            for name in ['edition.css', 'edition.js', 'chapters.css', 'portal.js', 'fitting.js', 'fitting.css']:
                (site / name).write_text('test', 'utf-8')
            page = site / 'index.html'
            page.write_text(
                '<html><head></head><body><header class="portal-header"><div class="portal-nav-shell">'
                '<nav class="portal-nav" id="portal-nav"><a href="catalog.html">Каталог</a></nav>'
                '</div></header><main>Body</main><script src="portal.js"></script></body></html>', 'utf-8')
            edition.mount(site)
            first = page.read_text('utf-8')
            chapter = site / 'catalog.html'
            chapter.write_text(first, 'utf-8')
            edition.mount(site)
            self.assertEqual(first, page.read_text('utf-8'))
            self.assertEqual(first.count('src="edition.js?'), 1)
            other = chapter.read_text('utf-8')
            self.assertNotIn('tonko-home', other)
            self.assertNotIn('src="edition.js', other)
            self.assertEqual(other.count('href="chapters.css?'), 1)
            self.assertEqual(other.count('id="issue-menu"'), 1)
            self.assertIn('<main>Body</main>', other)
            self.assertIn('catalog.html" aria-current="page"', other)
            self.assertNotIn('index.html" aria-current="page"', other)
            edition.mount(site)
            self.assertEqual(other, chapter.read_text('utf-8'))

    def test_cover_images_and_actions(self):
        html = (edition.SITE / 'index.html').read_text('utf-8')
        section = html.split('<section class="issue-cover"', 1)[1].split('</section>', 1)[0]
        self.assertEqual(len(re.findall(r'class="issue-spread\b', section)), 5)
        self.assertEqual(set(re.findall(r'data-crop="(\w+)"', section)), {'all', 'net', 'star', 'dot'})
        self.assertEqual(section.count('id="fit-start"'), 1)
        for image in re.findall(r'assets/responsive/[\w-]+\.webp', section):
            self.assertTrue((edition.SITE / image).is_file(), image)
        main = html.split('<main', 1)[1].split('</main>', 1)[0]
        # Live cards have their own duplicate guard. Check the fixed photography independently.
        main = re.sub(r'<!-- live-sections -->.*?<!-- /live-sections -->', '', main, flags=re.S)
        images = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', main)
        self.assertGreater(len(images), 12)
        self.assertEqual(len(images), len(set(images)), 'reused cover on the homepage')
        for group in ['featured', 'wardrobe', 'archive', 'business', 'practice']:
            self.assertEqual(html.count(f'id="issue-{group}"'), 1)
            self.assertEqual(html.count(f'aria-controls="issue-{group}"'), 1)
