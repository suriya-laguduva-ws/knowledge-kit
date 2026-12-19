import tempfile
import unittest
from pathlib import Path

from kit.core import library


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.library_dir = self.root / "library"
        self.data_dir = self.root / "data"
        self.library_dir.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_ingests_markdown_and_citations(self):
        (self.library_dir / "notes.md").write_text(
            "# Notes\n\none two three\n\n## Details\n\nfour five\n",
            encoding="utf-8",
        )
        ingested = library.add(self.library_dir, self.data_dir)
        document = ingested["documents"][0]
        self.assertEqual(document["title"], "Notes")
        self.assertEqual(document["path"], "notes.md")
        self.assertEqual(document["passages"][0]["document_id"], document["id"])
        self.assertIn("section", document["passages"][0])
        self.assertIn("line", document["passages"][0])

    def test_reingesting_replaces_documents(self):
        (self.library_dir / "notes.txt").write_text("hello", encoding="utf-8")
        first = library.add(self.library_dir, self.data_dir)
        second = library.add(self.library_dir, self.data_dir)
        self.assertEqual(len(first["documents"]), 1)
        self.assertEqual(len(second["documents"]), 1)

    def test_get_remove_and_filename_title(self):
        (self.library_dir / "plain.txt").write_text("hello", encoding="utf-8")
        ingested = library.add(self.library_dir, self.data_dir)
        document = ingested["documents"][0]
        self.assertEqual(document["title"], "plain.txt")
        self.assertEqual(library.get(self.data_dir, document["id"]), document)
        self.assertTrue(library.remove(self.data_dir, document["id"]))
        self.assertIsNone(library.get(self.data_dir, document["id"]))


if __name__ == "__main__":
    unittest.main()
