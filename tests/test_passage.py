import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import passage as page


class PassagePageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        words = " ".join(f"w{n}" for n in range(200))
        path = self.config.library_dir / "a.md"
        path.write_text(f"# Alpha\n\n## Part\n\n{words} <b>x</b>", encoding="utf-8")
        self.document = library.add(self.config.data_dir, path)
        self.app = App(features=[page])

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, value):
        request = Request(path="/passage", query={"id": value}, config=self.config)
        return self.app.dispatch(request)

    def pid(self, number):
        return page.passage_id(self.document["id"], number)

    def test_shows_passage_citation_neighbours_and_document_link(self):
        passages = self.document["passages"]
        self.assertGreaterEqual(len(passages), 3)
        body = self.call(self.pid(1)).body
        self.assertIn(passages[1]["text"], body)
        self.assertIn(passages[0]["text"], body)
        self.assertIn(passages[2]["text"], body)
        self.assertIn(f"Alpha &gt; Part, line {passages[1]['line']}", body)
        self.assertIn(f'href="/library?id={self.document["id"]}"', body)

    def test_first_and_last_passage_have_no_missing_neighbour(self):
        self.assertEqual(self.call(self.pid(0)).status, 200)
        self.assertIn("None", self.call(self.pid(0)).body)
        self.assertEqual(self.call(self.pid(len(self.document["passages"]) - 1)).status, 200)

    def test_text_is_escaped(self):
        body = self.call(self.pid(len(self.document["passages"]) - 1)).body
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", body)
        self.assertNotIn("<b>x</b>", body)

    def test_unknown_id_is_404(self):
        for value in ["", "nope", f"{self.document['id']}:99", f"{self.document['id']}:-1", "x:0"]:
            response = self.call(value)
            self.assertEqual(response.status, 404, value)
            self.assertIn("Passage not found", response.body)

    def test_not_in_menu(self):
        self.assertEqual(self.app.menu, [])


if __name__ == "__main__":
    unittest.main()
