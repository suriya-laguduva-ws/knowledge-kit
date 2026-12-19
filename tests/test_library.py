import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store
from kit.core.passages import split_passages


class LibraryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()

    def note(self, name, text):
        path = self.config.library_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_ingest_recurses_and_persists_titles_paths_and_passages(self):
        text = "```md\n# Not a heading\n```\n\n## First heading ##\n# Later\n" + "word " * 100
        note = self.note("nested/note.md", text)
        plain = self.note("plain.TXT", "No heading here.")
        self.note("ignored.csv", "not a note")
        self.note("underlined.md", "Setext heading\n==============\n\n# Later")

        library.ingest(self.config.data_dir, self.config.library_dir)

        documents = {Path(doc["path"]).name: doc for doc in library.list_all(self.config.data_dir)}
        self.assertEqual(set(documents), {"note.md", "plain.TXT", "underlined.md"})
        self.assertEqual(documents["note.md"]["title"], "First heading")
        self.assertEqual(documents["note.md"]["path"], str(note.resolve()))
        self.assertEqual(documents["note.md"]["passages"], split_passages(text))
        self.assertEqual(documents["plain.TXT"]["title"], plain.name)
        self.assertEqual(documents["underlined.md"]["title"], "Setext heading")
        self.assertEqual(len(store.load(self.config.data_dir, "library", {})["documents"]), 3)

    def test_reingest_updates_same_id_without_duplicating_same_named_files(self):
        path = self.note("one/note.md", "# Original")
        self.note("two/note.md", "# Other")
        original = library.add(self.config.data_dir, path)
        path.write_text("# Updated", encoding="utf-8")

        for _ in range(2):
            library.ingest(self.config.data_dir, self.config.library_dir)

        self.assertEqual(len(library.list_all(self.config.data_dir)), 2)
        updated = library.get(self.config.data_dir, original["id"])
        self.assertEqual(updated, {**original, "title": "Updated", "passages": ["# Updated"]})

    def test_remove_keeps_source_and_readding_restores_id(self):
        path = self.note("note.md", "# Title")
        doc = library.add(self.config.data_dir, path)
        self.assertTrue(library.remove(self.config.data_dir, doc["id"]))
        self.assertIsNone(library.get(self.config.data_dir, doc["id"]))
        self.assertFalse(library.remove(self.config.data_dir, doc["id"]))
        self.assertTrue(path.is_file())
        self.assertEqual(library.add(self.config.data_dir, path), doc)

    def test_home_ingest_button_updates_count_without_duplicates(self):
        self.note("one.md", "# One")
        self.note("nested/two.txt", "Two")
        app = App(features=[])

        def home(method="GET"):
            return app.dispatch(Request(method=method, config=self.config))

        self.assertIn('<form method="post" action="/"><button type="submit">Ingest</button>', home().body)
        self.assertIn("0 documents", home().body)
        for _ in range(2):
            response = home("POST")
            self.assertEqual(response.status, 303)
            self.assertEqual(response.headers["Location"], "/")
            self.assertIn("2 documents", home().body)

    def test_ingest_failure_shows_error_and_preserves_index(self):
        existing = library.add(self.config.data_dir, self.note("existing.md", "# Existing"))
        self.note("new.txt", "Valid note")
        self.note("unreadable.txt", "").write_bytes(b"\xff")

        with contextlib.redirect_stderr(io.StringIO()):
            response = App(features=[]).dispatch(Request(method="POST", config=self.config))

        self.assertEqual(response.status, 500)
        self.assertIn("Something went wrong", response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [existing])
