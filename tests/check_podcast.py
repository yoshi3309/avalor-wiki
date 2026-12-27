"""Check publishing gates and rendered podcast behavior without exposing a draft."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import unittest
import yaml
from PIL import Image
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from podcast import load_podcast, SERIES
from social_cards import card, image_source
from site_quality import Page
from media_optimization import generate_media
from site_media_delivery import publish_optimized_media
from urllib.parse import quote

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

    def test_existing_cms_episode_records(self):
        # Use snapshots of both original CMS episode records so later editorial
        # updates do not break this regression or mask the YAML conversions.
        expected = {
            "beforetherewasavalor": ("2026-12-20", "26:21"),
            "uponheroeshill": ("2026-12-20", "31:21"),
        }
        for ident in expected:
            source = ROOT/f"tests/fixtures/podcast/{ident}.yml"
            raw = source.read_text(encoding="utf-8")
            (self.root/f"content/podcast/{ident}.yml").write_text(raw, encoding="utf-8")
            row = yaml.safe_load(raw)
            for field in ("cover", "audio_file"):
                path = self.root/row[field].lstrip("/")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"test fixture only")
        show, rows = load_podcast(self.root, self.articles)
        self.assertEqual([row["id"] for row in rows], ["uponheroeshill", "beforetherewasavalor"])
        for episode in rows:
            self.assertEqual((episode["date"], episode["duration"]), expected[episode["id"]])
            self.assertEqual(episode["date_display"], "20 December 2026")
            page = self.render("podcast-episode.html", root="../../", podcast=show, episode=episode)
            self.assertIn(episode["duration"], page)
            self.assertIn(episode["audio"], page)

    def test_quoted_and_unquoted_runtime_and_date(self):
        for runtime in ("01:02", "26:21", "1:02:03", "60:00"):
            for quoted in (False, True):
                with self.subTest(runtime=runtime, quoted=quoted):
                    self.write()
                    path = self.root/"content/podcast/episode-test.yml"
                    raw = path.read_text(encoding="utf-8")
                    if not quoted:
                        raw = raw.replace("date: '2026-12-20'", "date: 2026-12-20")
                    raw = raw.replace("duration: '22:34'", "duration: " + (f"'{runtime}'" if quoted else runtime))
                    path.write_text(raw, encoding="utf-8")
                    _, rows = load_podcast(self.root, self.articles)
                    self.assertEqual(rows[0]["date"], "2026-12-20")
                    self.assertEqual(rows[0]["duration"], runtime)

    def test_invalid_date_and_runtime_fail_closed(self):
        for field, value in (
                ("date", "2026-02-30"), ("date", "123"), ("date", "null"),
                ("date", "2026-12-20T12:30:00Z"),
                ("duration", "1581"), ("duration", "true"), ("duration", "0:00"),
                ("duration", "1:2"), ("duration", "1:60"), ("duration", "1:60:00"),
                ("duration", "123:21"), ("duration", "null")):
            with self.subTest(field=field, value=value):
                self.write()
                path = self.root/"content/podcast/episode-test.yml"
                raw = path.read_text(encoding="utf-8")
                raw = raw.replace(f"{field}: " + ("'2026-12-20'" if field == "date" else "'22:34'"), f"{field}: {value}")
                path.write_text(raw, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_podcast(self.root, self.articles)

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

    def test_cms_uploads_with_spaces(self):
        # Episode 6's real cover filename was uploaded unchanged by Pages CMS.
        cover = "assets/uploads/podcast/Emerald Monarchs of Avalor.png"
        audio = "assets/uploads/podcast/An Inheritance of Crowns.m4a"
        Image.new("RGB", (640, 640), "#cfa461").save(self.root/cover)
        (self.root/audio).write_bytes(b"test fixture only")
        self.write(cover="/"+cover, cover_alt="Approved volume cover", audio_file="/"+audio)
        show, rows = load_podcast(self.root, self.articles)
        self.assertEqual(rows[0]["cover"], cover)
        self.assertEqual(rows[0]["audio"], audio)
        self.assertEqual(show["groups"][0]["cover"], cover)
        self.assertEqual(image_source(self.root, cover), self.root/cover)
        site = self.root/"_site"
        shutil.copytree(self.root/"assets", site/"assets")
        for path, page in (
                ("podcast/index.html", self.render("podcast.html", podcast=show, episodes=rows, series=SERIES)),
                ("podcast/episode-test/index.html", self.render("podcast-episode.html", root="../../", podcast=show, episode=rows[0]))):
            self.assertIn("Emerald%20Monarchs%20of%20Avalor.png", page)
            self.assertIn("An%20Inheritance%20of%20Crowns.m4a", page)
            (site/path).parent.mkdir(parents=True, exist_ok=True)
            (site/path).write_text(page, encoding="utf-8")
        catalog = generate_media(self.root, site)
        result = publish_optimized_media(site, catalog)
        variant = max(catalog[cover]["variants"], key=lambda v: v["width"])["path"]
        self.assertTrue((site/variant).is_file())
        self.assertFalse((site/cover).exists())
        self.assertTrue((site/audio).is_file())
        self.assertEqual(result["remaining_audio"]["count"], 2)
        for path in ("podcast/index.html", "podcast/episode-test/index.html"):
            page = (site/path).read_text(encoding="utf-8")
            self.assertIn(quote(variant), page)
            self.assertNotIn(quote(cover), page)
            self.assertIn(quote(audio), page)
        generated = card(self.root, self.root/"_site", "podcast/episode-test", rows[0]["title"],
                         rows[0]["summary"], "Audio documentary", cover)
        self.assertTrue((self.root/"_site"/generated).is_file())

    def test_cms_audio_filenames_with_apostrophes(self):
        # The re-upload of Misfits Managed S01E02 uses the original filename,
        # including spaces and a straight apostrophe. Curly punctuation is safe too.
        for name in ("2 - He Literally Said Don't Touch the Water - Compress.m4a",
                     "Don’t Touch the Water.m4a"):
            with self.subTest(name=name):
                audio = "assets/uploads/podcast/" + name
                (self.root/audio).write_bytes(b"test fixture only")
                self.write(audio_file="/"+audio)
                show, rows = load_podcast(self.root, self.articles)
                self.assertEqual(rows[0]["audio"], audio)
                page = self.render("podcast-episode.html", root="../../", podcast=show, episode=rows[0])
                self.assertIn(quote(audio), page)
                self.assertNotIn(audio, page)
        site = self.root/"_site"
        shutil.copytree(self.root/"assets", site/"assets")
        result = publish_optimized_media(site, {})
        self.assertEqual(result["remaining_audio"]["count"], 3)
        self.assertEqual(result["remaining_non_audio"]["count"], 0)

    def test_audio_path_rejections_are_preserved(self):
        private = self.root/"private.m4a"
        private.write_bytes(b"not a public asset")
        (self.root/"assets/uploads/podcast/linked.m4a").symlink_to(private)
        (self.root/"assets/uploads/private.m4a").write_bytes(b"outside podcast directory")
        for name in ("bad#name.m4a", "bad?name.m4a", "bad%27name.m4a", "not-audio.exe"):
            (self.root/"assets/uploads/podcast"/name).write_bytes(b"disallowed filename")
        for name in ("../private.m4a", "linked.m4a", "bad#name.m4a",
                     "bad?name.m4a", "bad%27name.m4a", "not-audio.exe"):
            with self.subTest(name=name):
                self.write(audio_file="/assets/uploads/podcast/"+name)
                with self.assertRaises(ValueError):
                    load_podcast(self.root, self.articles)

    def test_asset_paths_still_fail_closed(self):
        private = self.root/"private.png"
        private.write_bytes(b"not an approved asset")
        (self.root/"assets/uploads/podcast/linked.png").symlink_to(private)
        for cover in ("private.png", "assets/uploads/../../private.png",
                      "assets/uploads/podcast/Emerald%20Monarchs.png",
                      "assets/uploads/podcast/linked.png",
                      "assets/uploads/podcast/bad#name.png",
                      "assets/uploads/podcast/bad?name.png"):
            with self.subTest(cover=cover):
                self.write(cover=cover, cover_alt="Test")
                with self.assertRaises(ValueError):
                    load_podcast(self.root, self.articles)
                self.assertIsNone(image_source(self.root, cover))

    def test_share_copy_is_independent_of_episode_body(self):
        summary = "The full episode description.\n\nAnother paragraph with <details>."
        self.write(summary=summary, share_title="Short sharing title",
                   share_description="A distinct share teaser.")
        show, rows = load_podcast(self.root, self.articles)
        episode = rows[0]
        self.assertEqual(episode["summary"], summary)
        self.assertEqual(episode["share_title"], "Short sharing title")
        self.assertEqual(episode["share_description"], "A distinct share teaser.")
        page = self.render("podcast-episode.html", podcast=show, episode=episode)
        landing = self.render("podcast.html", podcast=show, episodes=rows, series=SERIES)
        self.assertIn('<p class="podcast-deck">The full episode description.</p>', page)
        self.assertIn('<p class="podcast-deck">Another paragraph with &lt;details&gt;.</p>', page)
        self.assertIn("The full episode description.", landing)
        for html in (page, landing):
            self.assertNotIn("A distinct share teaser.", html)
            self.assertNotIn("Short sharing title", html)

    def test_share_copy_fallback_and_validation(self):
        for changes in ({}, {"share_title": "  ", "share_description": None},
                        {"share_title": None, "share_description": "  "}):
            with self.subTest(changes=changes):
                self.write(**changes)
                _, rows = load_podcast(self.root, self.articles)
                self.assertEqual(rows[0]["share_title"], "")
                self.assertEqual(rows[0]["share_description"], rows[0]["summary"])
        for field in ("share_title", "share_description"):
            with self.subTest(field=field):
                self.write(**{field: ["not text"]})
                with self.assertRaisesRegex(ValueError, field):
                    load_podcast(self.root, self.articles)

    def test_volume_library_grouping_and_legacy_titles(self):
        self.write(title="Volume 1: The Age of Founders - First Story")
        self.write(id="episode-two", number=2, title="Volume 1: The Age of Founders - Second Story")
        self.write(id="episode-three", number=3, title="Full third episode title",
                   volume_number=2, volume_title="The Emerald Monarchs", episode_title="Third Story")
        self.write(id="portrait-one", number=None, title="A portrait", series="portraits")
        self.write(id="draft", number=4, published=False, summary="DO NOT SHOW")
        show, rows = load_podcast(self.root, self.articles)
        self.assertEqual([g["title"] for g in show["groups"]],
                         ["The Age of Founders", "The Emerald Monarchs", "Portraits"])
        self.assertEqual([e["episode_title"] for e in show["groups"][0]["episodes"]],
                         ["First Story", "Second Story"])
        self.assertEqual(show["groups"][1]["episodes"][0]["episode_title"], "Third Story")
        landing = self.render("podcast.html", podcast=show, episodes=rows, series=SERIES)
        self.assertEqual(landing.count('data-podcast-group '), 3)
        self.assertEqual(landing.count('class="podcast-row"'), 4)
        self.assertIn('href="../podcast/episode-test/"', landing)
        self.assertIn('data-podcast-search', landing)
        self.assertIn('data-podcast-sort', landing)
        self.assertIn('data-podcast-autoplay', landing)
        self.assertIn('data-podcast-audio', landing)
        self.assertNotIn("DO NOT SHOW", landing)
        self.assertNotIn("podcast-grid", landing)
        self.assertIn("Full third episode title", self.render("podcast-episode.html",
                      podcast=show, episode=show["groups"][1]["episodes"][0]))
        parsed = Page()
        parsed.feed(landing)
        self.assertEqual(parsed.headings, 1)
        self.assertEqual(parsed.missing_alt, 0)
        self.assertFalse(parsed.duplicates)

    def test_prefixed_cms_volume_title_matches_legacy_records(self):
        self.write(title="Volume 1: The Age of Founders - First Story")
        self.write(id="episode-five", number=5,
                   title="Volume 1: The Age of Founders - The Fall of the Black Tower",
                   volume_number=1, volume_title="Volume 1: The Age of Founders")
        self.write(id="episode-six", number=6, title="First story in volume two",
                   volume_number=2, volume_title="Volume 2: The Emerald Monarchs")
        show, rows = load_podcast(self.root, self.articles)
        self.assertEqual([group["title"] for group in show["groups"]],
                         ["The Age of Founders", "The Emerald Monarchs"])
        self.assertEqual([episode["number"] for episode in show["groups"][0]["episodes"]], [1, 5])
        self.assertEqual(rows[1]["title"], "Volume 1: The Age of Founders - The Fall of the Black Tower")

    def test_volume_metadata_must_be_complete_and_consistent(self):
        for changes in ({"volume_number": 1}, {"volume_title": "Title"},
                        {"volume_number": -1, "volume_title": "Title"},
                        {"volume_number": "1", "volume_title": "Title"},
                        {"volume_number": 1, "volume_title": "Volume 2: Title"},
                        {"volume_number": 1, "volume_title": "Volume 1:"}):
            with self.subTest(changes=changes):
                self.write(**changes)
                with self.assertRaisesRegex(ValueError, "volume"):
                    load_podcast(self.root, self.articles)
        self.write(volume_number=1, volume_title="One")
        self.write(id="different", number=2, volume_number=1, volume_title="Different")
        with self.assertRaisesRegex(ValueError, "inconsistent title"):
            load_podcast(self.root, self.articles)

    def test_external_and_portraits(self):
        self.write(id="portrait-test", series="portraits", number=None, audio_file="", audio_url="https://example.test/episode.mp3")
        show, rows = load_podcast(self.root, self.articles)
        self.assertIsNone(rows[0]["number"])
        self.assertTrue(rows[0]["external_audio"])
        page = self.render("podcast-episode.html", podcast=show, episode=rows[0])
        self.assertIn('src="https://example.test/episode.mp3"', page)
        self.assertNotIn('href="https://example.test/episode.mp3" download', page)

    def test_hall_series_and_season_numbering(self):
        self.write(title="Volume 1: The Age of Founders - First Story")
        self.write(id="history-two", number=2, volume_number=1, volume_title="")
        for folder, rows in (
            ("portraits", [{"id": "portrait-one", "number": 1}]),
            ("misfits-managed", [{"id": "campaign-one", "number": 1, "season_number": 1},
                                {"id": "campaign-two", "number": 1, "season_number": 2, "season_title": "Another campaign"}])):
            path = self.root/"content/podcast"/folder
            path.mkdir()
            for changes in rows:
                row = {**self.record, **changes}
                row.pop("series")
                (path/(row["id"]+".yml")).write_text(yaml.safe_dump(row))
        show, rows = load_podcast(self.root, self.articles)
        self.assertEqual([s["key"] for s in show["series"]], ["history", "portraits", "misfits-managed"])
        history, portraits, misfits = show["series"]
        self.assertEqual(len(history["episodes"]), 2)
        self.assertEqual(len(portraits["episodes"]), 1)
        self.assertEqual([g["title"] for g in misfits["groups"]], ["Escape from Blackwater Bay", "Another campaign"])
        hall = self.render("podcast-hall.html", podcast=show, episodes=rows)
        self.assertIn('href="../podcast/misfits-managed/"', hall)
        self.assertEqual(hall.count('class="podcast-cover podcast-release-art"'), 3)
        page = self.render("podcast.html", podcast=misfits, episodes=misfits["episodes"], series=SERIES, series_page="misfits-managed")
        self.assertIn("Season 1", page)
        self.assertIn("Season 2", page)
        self.assertNotIn("First Story", page)
        self.assertIn('data-season="2"', page)
        duplicate = self.root/"content/podcast/misfits-managed/dupe.yml"
        duplicate.write_text(yaml.safe_dump({**self.record, "id": "dupe", "series": "misfits-managed", "season_number": 1}))
        with self.assertRaisesRegex(ValueError, "unique"):
            load_podcast(self.root, self.articles)
        duplicate.unlink()
        self.write(id="history", number=3)
        with self.assertRaisesRegex(ValueError, "episode ID"):
            load_podcast(self.root, self.articles)

    def test_permanent_series_cover_is_independent_of_episode_art(self):
        for name in ("portrait-main.webp", "portrait-episode.webp", "misfits-main.webp"):
            Image.new("RGB", (64, 64)).save(self.root/"assets/uploads/podcast"/name)
        settings = self.root/"data/podcast.yml"
        settings.write_text(settings.read_text() + """
portraits_cover: assets/uploads/podcast/portrait-main.webp
portraits_cover_alt: Permanent Portraits artwork
misfits_managed_cover: assets/uploads/podcast/misfits-main.webp
misfits_managed_cover_alt: Permanent Misfits artwork
""")
        self.write(series="portraits", cover="assets/uploads/podcast/portrait-episode.webp", cover_alt="Episode art")
        show, rows = load_podcast(self.root, self.articles)
        portraits = next(s for s in show["series"] if s["key"] == "portraits")
        misfits = next(s for s in show["series"] if s["key"] == "misfits-managed")
        self.assertTrue(portraits["cover"].endswith("portrait-main.webp"))
        self.assertTrue(misfits["cover"].endswith("misfits-main.webp"))
        self.assertTrue(rows[0]["cover"].endswith("portrait-episode.webp"))
        self.assertTrue(portraits["groups"][0]["cover"].endswith("portrait-episode.webp"))
        hall = self.render("podcast-hall.html", podcast=show, episodes=rows)
        self.assertIn("portrait-main.webp", hall)
        self.assertIn("misfits-main.webp", hall)
        self.assertIn("podcast-master-art", hall)
        settings.write_text(settings.read_text().replace("misfits-main.webp", "missing.webp"))
        with self.assertRaisesRegex(ValueError, "approved public asset"):
            load_podcast(self.root, self.articles)

    def test_hall_coming_soon_and_draft_privacy(self):
        self.write(published=False, summary="DO NOT RENDER")
        show, rows = load_podcast(self.root, self.articles)
        hall = self.render("podcast-hall.html", podcast=show, episodes=rows)
        self.assertEqual(hall.count("Coming soon"), 3)
        self.assertNotIn("DO NOT RENDER", hall)
        self.assertNotIn("<audio", hall)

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
