"""Check publishing gates and rendered podcast behavior without exposing a draft."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
import yaml
from PIL import Image
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from podcast import load_podcast, SERIES
from social_cards import card
from site_quality import Page

class PodcastTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for directory in ("data", "content/podcast", "assets/uploads/podcast"):
            (self.root/directory).mkdir(parents=True)
        (self.root/"data/podcast.yml").write_text("title: The History of Avalor\ndescription: Public podcast\n", encoding="utf-8")
        self.articles = {"renada": {"slug": "renada", "title": "Renada", "category": "Kingdoms & Places"}}
        self.record = {"id": "episode-test", "title": "Test episode", "summary": "An approved synopsis.",
            "series": "history", "number": 1, "date": "2026-12-20", "duration": "22:34",
            "audio_file": "/assets/uploads/podcast/test.mp3", "published": True,
            "related": ["renada"], "notes": "A note", "transcript": "Narration."
        }
        (self.root/"assets/uploads/podcast/test.mp3").write_bytes(b"test fixture only")
        self.env = Environment(loader=FileSystemLoader(ROOT/"templates"), autoescape=select_autoescape(["html"]))

    def write(self, **changes):
        row = {**self.record, **changes}
        (self.root/("content/podcast/"+row["id"]+".yml")).write_text(yaml.safe_dump(row), encoding="utf-8")

    def render(self, template, **values):
        context = dict(root="../", page_type="podcast", title="Podcast", description="A public documentary",
            canonical_url="https://example.test/podcast/", social_image="https://example.test/card.jpg",
            social_title="Podcast", social_description="A documentary", social_image_alt="Preview", social_type="website",
            total_count=1, categories=[], crumbs="Podcast")
        return self.env.get_template(template).render(**{**context, **values})

    def test_empty_and_unpublished(self):
        self.write(published=False, summary="DO NOT RENDER")
        show, rows = load_podcast(self.root, self.articles)
        self.assertEqual(rows, [])
        landing = self.render("podcast.html", podcast=show, episodes=rows, series=SERIES)
        self.assertIn("first recordings are in preparation", landing)
        self.assertNotIn("DO NOT RENDER", landing)
        self.assertNotIn("<audio", landing)

    def test_local_playback_art_links_and_social(self):
        Image.new("RGB", (640,640), "#cfa461").save(self.root/"assets/uploads/podcast/cover.jpg")
        self.write(cover="/assets/uploads/podcast/cover.jpg", cover_alt="Approved test cover")
        show, rows = load_podcast(self.root, self.articles)
        episode = rows[0]
        landing = self.render("podcast.html", podcast=show, episodes=rows, series=SERIES)
        page = self.render("podcast-episode.html", root="../../", podcast=show, episode=episode)
        self.assertIn('href="../podcast/episode-test/"', landing)
        self.assertIn('data-podcast-series="history"', landing)
        self.assertIn('src="../../assets/uploads/podcast/test.mp3"', page)
        self.assertIn('download', page)
        self.assertIn('alt="Approved test cover"', page)
        self.assertIn('href="../../articles/renada/"', page)
        self.assertIn("Narration.", page)
        self.assertIn('data-podcast-copy', page)
        parsed = Page()
        parsed.feed(page)
        self.assertEqual(parsed.headings, 1)
        self.assertEqual(parsed.missing_alt, 0)
        self.assertFalse(parsed.duplicates)
        generated = card(self.root, self.root/"_site", "podcast/episode-test", episode["title"], episode["summary"],
            "Audio documentary", episode["cover"])
        with Image.open(self.root/"_site"/generated) as img:
            self.assertEqual(img.size, (1200,630))
            self.assertEqual(img.format, "JPEG")

    def test_external_and_portraits(self):
        self.write(id="portrait-test", series="portraits", number=None, audio_file="", audio_url="https://example.test/episode.mp3")
        show, rows = load_podcast(self.root, self.articles)
        self.assertIsNone(rows[0]["number"])
        self.assertTrue(rows[0]["external_audio"])
        page = self.render("podcast-episode.html", podcast=show, episode=rows[0])
        self.assertIn('src="https://example.test/episode.mp3"', page)
        self.assertNotIn('href="https://example.test/episode.mp3" download', page)

    def test_missing_audio_and_unknown_related_fail_closed(self):
        for changes in ({"audio_file": ""}, {"audio_file":"assets/uploads/podcast/missing.mp3"},
                        {"audio_url":"https://example.test/audio"}, {"related":["unknown"]},
                        {"number":None}, {"cover": "assets/uploads/podcast/image.jpg"}):
            with self.subTest(changes=changes):
                self.write(**changes)
                with self.assertRaises(ValueError):
                    load_podcast(self.root, self.articles)

if __name__ == "__main__":
    unittest.main()
