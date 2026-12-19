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

    def test_ingest_recurses_and_persists_titles_paths_passages_and_citations(self):
        text = "```md\n# Not a heading\n```\n\n## First heading ##\n# Later\n" + "word " * 100
        note = self.note("nested/note.md", text)
        plain = self.note("plain.TXT", "No heading here.")
        sectioned = self.note("section.md", "# Overview\n\nUseful details.")
        self.note("ignored.csv", "not a note")
        self.note("underlined.md", "Setext heading\n==============\n\n# Later")

        library.ingest(self.config.data_dir, self.config.library_dir)

        documents = {Path(doc["path"]).name: doc for doc in library.list_all(self.config.data_dir)}
        self.assertEqual(set(documents), {"note.md", "plain.TXT", "section.md", "underlined.md"})
        self.assertEqual(documents["note.md"]["title"], "First heading")
        self.assertEqual(documents["note.md"]["path"], str(note.resolve()))
        self.assertEqual(
            [passage["text"] for passage in documents["note.md"]["passages"]],
            split_passages(text),
        )
        self.assertEqual(documents["note.md"]["passages"][0]["line"], 1)
        sectioned_passage = documents[sectioned.name]["passages"][0]
        self.assertEqual(sectioned_passage["section"], "Overview")
        self.assertEqual(sectioned_passage["line"], 1)
        self.assertEqual(documents["plain.TXT"]["title"], plain.name)
        self.assertEqual(documents["underlined.md"]["title"], "Setext heading")
        self.assertEqual(len(store.load(self.config.data_dir, "library", {})["documents"]), 4)

    def test_reingest_replaces_documents_and_preserves_citations(self):
        self.note("notes.md", "# Notes\n\nFirst section.\n\n## Details\n\nMore information.")
        first = library.reingest(self.config.data_dir, self.config.library_dir)
        (self.config.library_dir / "notes.md").unlink()
        self.note("new.md", "# New\nFresh content.")
        second = library.reingest(self.config.data_dir, self.config.library_dir)

        self.assertEqual([doc["title"] for doc in first["documents"]], ["Notes"])
        self.assertEqual([doc["title"] for doc in second["documents"]], ["New"])
        passage = second["documents"][0]["passages"][0]
        self.assertEqual(passage["document_id"], second["documents"][0]["id"])
        self.assertEqual(passage["section"], "New")
        self.assertEqual(passage["line"], 1)

    def test_ingest_page_replaces_library_and_reports_count(self):
        self.note("notes.md", "# Notes\n\nUseful details.")

        response = App().dispatch(
            Request(method="POST", path="/ingest", config=self.config)
        )

        self.assertEqual(response.status, 200)
        self.assertIn("Ingested 1 document.", response.body)
        self.assertEqual(library.list_all(self.config.data_dir)[0]["title"], "Notes")

    def test_ensure_citations_migrates_legacy_passages(self):
        path = self.note("legacy.md", "# Legacy\n\nOld content.")
        store.save(
            self.config.data_dir,
            "library",
            {
                "documents": [
                    {
                        "id": "legacy",
                        "title": "Legacy",
                        "path": str(path),
                        "passages": ["# Legacy Old content."],
                    }
                ]
            },
        )

        migrated = library.ensure_citations(self.config.library_dir, self.config.data_dir)

        passage = migrated["documents"][0]["passages"][0]
        self.assertEqual(passage["document_id"], migrated["documents"][0]["id"])
        self.assertEqual(passage["section"], "Legacy")
        self.assertEqual(passage["line"], 1)

    def test_add_and_remove_preserve_id_for_same_file(self):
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


if __name__ == "__main__":
    unittest.main()
