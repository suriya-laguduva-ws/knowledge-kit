import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import stats as page


class StatsPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App(features=[page])

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, text):
        path = self.config.library_dir / name
        path.write_text(text, encoding="utf-8")
        library.add(self.config.data_dir, path)

    def call(self):
        return self.app.dispatch(Request(method="GET", path="/stats", query={}, form={}, config=self.config))

    def test_empty_library(self):
        self.assertIn("The library is empty", self.call().body)

    def test_counts_words_from_document_text_not_passages(self):
        self.add("a.md", "# Alpha\n\n" + " ".join(f"w{i}" for i in range(100)))
        stats = page.compute(library.list_all(self.config.data_dir))
        self.assertEqual(stats["documents"], 1)
        self.assertEqual(stats["passages"], 2)
        self.assertEqual(stats["words"], 101)
        self.assertAlmostEqual(stats["average"], 50.5)
        body = self.call().body
        self.assertIn("Words: 101", body)
        self.assertIn("50.5", body)

    def test_largest_documents_limited_and_ordered(self):
        for i in range(12):
            self.add(f"d{i}.md", "# D%d\n\n" % i + "word " * i)
        stats = page.compute(library.list_all(self.config.data_dir))
        self.assertEqual(len(stats["largest"]), 10)
        counts = [count for _, count in stats["largest"]]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_frequent_words_skip_common_and_limit_to_20(self):
        text = "the the the the zebra zebra " + " ".join(f"x{i}" for i in range(30))
        self.add("a.md", text)
        words = dict(page.compute(library.list_all(self.config.data_dir))["top_words"])
        self.assertNotIn("the", words)
        self.assertEqual(words["zebra"], 2)
        self.assertEqual(len(words), 20)

    def test_titles_and_words_are_escaped(self):
        self.add("a.md", "# <script>x</script>\n\n<img>")
        body = self.call().body
        self.assertNotIn("<script>x", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
