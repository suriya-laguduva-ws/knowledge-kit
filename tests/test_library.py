import tempfile
import unittest
import os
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

    def test_add_reads_markdown_and_text_recursively(self):
        (self.library_dir / "nested").mkdir()
        (self.library_dir / "alpha.md").write_text("# Alpha\nOne two three.", encoding="utf-8")
        (self.library_dir / "nested" / "plain.txt").write_text("Plain text.", encoding="utf-8")
        (self.library_dir / "ignored.rtf").write_text("Ignore me.", encoding="utf-8")

        result = library.add(self.library_dir, self.data_dir)
        documents = result["documents"]

        self.assertEqual(len(documents), 2)
        alpha = library.get(self.data_dir, "alpha.md")
        self.assertEqual(alpha["title"], "Alpha")
        self.assertTrue(alpha["passages"])
        plain = library.get("nested/plain.txt", self.data_dir)
        self.assertEqual(plain["title"], "plain.txt")

    def test_ingesting_twice_has_no_duplicates(self):
        (self.library_dir / "note.md").write_text("# Note\nText.", encoding="utf-8")

        library.add(self.library_dir, self.data_dir)
        library.add(self.library_dir, self.data_dir)

        documents = library.list_all(self.data_dir)
        self.assertEqual(len(documents), 1)

    def test_remove_deletes_a_document(self):
        path = self.library_dir / "note.txt"
        path.write_text("Text.", encoding="utf-8")
        library.add(self.library_dir, self.data_dir)
        document = library.list_all(self.data_dir)[0]

        library.remove(self.data_dir, document["id"])

        self.assertIsNone(library.get(self.data_dir, document["id"]))

    def test_title_ignores_fenced_headings_and_reads_setext_headings(self):
        (self.library_dir / "fenced.md").write_text(
            "```markdown\n# Not a heading\n```\n\nSetext title\n============\n",
            encoding="utf-8",
        )

        document = library.add(self.library_dir, self.data_dir)["documents"][0]

        self.assertEqual(document["title"], "Setext title")

    def test_relative_and_absolute_paths_deduplicate_the_same_document(self):
        path = self.library_dir / "note.md"
        path.write_text("# Note\nText.", encoding="utf-8")
        relative_library = Path(os.path.relpath(self.library_dir, Path.cwd()))

        library.add(relative_library, self.data_dir)
        library.add(self.library_dir, self.data_dir)

        documents = library.list_all(self.data_dir)
        self.assertEqual(len(documents), 1)


if __name__ == "__main__":
    unittest.main()
