import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.core.search import search


class SearchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.add_document("retrieval.md", "# Retrieval\nVector retrieval finds relevant passages.")
        self.add_document("cooking.md", "# Cooking\nFresh bread needs flour and water.")

    def add_document(self, name, content):
        path = self.config.library_dir / name
        path.write_text(content, encoding="utf-8")
        return library.add(self.config.data_dir, path)

    def get(self, path, **query):
        return App().dispatch(Request(path=path, query=query, config=self.config))

    def test_search_ranks_matching_passages_and_is_case_insensitive(self):
        self.add_document("vector.md", "# Vector\nVector notes.")
        lower = search(self.config.data_dir, "vector retrieval")
        upper = search(self.config.data_dir, "VECTOR RETRIEVAL")

        self.assertEqual(lower, upper)
        self.assertEqual(lower[0]["title"], "Retrieval")
        self.assertEqual([result["title"] for result in lower], ["Retrieval", "Vector"])
        self.assertGreaterEqual(lower[0]["score"], lower[1]["score"])
        self.assertGreater(lower[0]["score"], 0)
        self.assertIn("Vector retrieval", lower[0]["passage"])

    def test_common_words_do_not_match_and_unmatched_query_has_no_results(self):
        self.assertEqual(search(self.config.data_dir, "the and is"), [])
        self.assertEqual(
            search(self.config.data_dir, "the vector and"),
            search(self.config.data_dir, "vector"),
        )
        self.assertEqual(search(self.config.data_dir, "volcano"), [])

    def test_search_returns_at_most_ten_positive_results(self):
        for number in range(12):
            self.add_document(f"note-{number}.md", f"Searchable passage {number}")

        results = search(self.config.data_dir, "searchable", limit=20)

        self.assertEqual(len(results), 10)
        self.assertTrue(all(result["score"] > 0 for result in results))

    def test_search_page_shows_empty_and_no_match_messages(self):
        self.assertIn("Type a query", self.get("/search").body)
        self.assertIn("No results", self.get("/search", q="volcano").body)

    def test_search_page_shows_escaped_results_and_citations(self):
        self.add_document("unsafe.md", "# Unsafe\n<script>searchable</script>")

        response = self.get("/search", q="searchable")

        self.assertEqual(response.status, 200)
        self.assertIn("Score:", response.body)
        self.assertIn("Unsafe &gt; Unsafe, line 1", response.body)
        self.assertIn("&lt;script&gt;searchable&lt;/script&gt;", response.body)
        self.assertNotIn("<script>searchable</script>", response.body)

    def test_search_page_escapes_query_in_form(self):
        response = self.get("/search", q='"<script>')

        self.assertIn('value="&quot;&lt;script&gt;"', response.body)
        self.assertNotIn('value="<script>"', response.body)


if __name__ == "__main__":
    unittest.main()
