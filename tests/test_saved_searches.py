import json
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config


class SavedSearchesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.app = App()

    def call(self, method="GET", form=None):
        request = Request(method=method, path="/saved-searches", query={}, form=form or {}, config=self.config)
        return self.app.dispatch(request)

    def save(self, name, query):
        return self.call("POST", {"action": "save", "name": name, "q": query})

    def saved(self):
        return json.loads((self.config.data_dir / "saved-searches.json").read_text(encoding="utf-8"))

    def test_saves_and_links_to_search(self):
        self.save("rag", "vector retrieval & more")
        self.assertEqual(self.saved(), [{"name": "rag", "query": "vector retrieval & more"}])
        self.assertIn('href="/search?q=vector%20retrieval%20%26%20more"', self.call().body)

    def test_same_name_replaces_and_tells_the_user(self):
        self.save("rag", "old")
        body = self.save("rag", "new").body
        self.assertEqual(self.saved(), [{"name": "rag", "query": "new"}])
        self.assertIn("Replaced", body)

    def test_delete(self):
        self.save("rag", "old")
        self.call("POST", {"action": "delete", "name": "rag"})
        self.assertEqual(self.saved(), [])
        self.assertIn("No saved searches", self.call().body)

    def test_empty_input_shows_error_and_saves_nothing(self):
        self.assertIn('class="error"', self.save(" ", "x").body)
        self.assertIn('class="error"', self.save("a", " ").body)
        self.assertFalse((self.config.data_dir / "saved-searches.json").exists())

    def test_text_is_escaped(self):
        self.save("<script>x</script>", "<b>")
        body = self.call().body
        self.assertNotIn("<script>x", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
