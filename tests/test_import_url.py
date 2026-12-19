import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import Request
from kit.config import Config
from kit.core import library
from kit.features import import_url

FIXTURE = Path(__file__).parent / "fixtures" / "page.html"


class ImportUrlTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.html = FIXTURE.read_text(encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, url, fetch):
        request = Request(method="POST", path="/import-url", form={"url": url}, config=self.config)
        with mock.patch.object(import_url, "fetch", fetch):
            return import_url.handle(request)

    def test_page_has_address_field_and_add_button(self):
        body = import_url.handle(Request(config=self.config)).body
        self.assertIn('name="url"', body)
        self.assertIn(">Add<", body)

    def test_extract_removes_tags_and_keeps_title(self):
        title, text = import_url.extract(self.html)
        self.assertEqual(title, "Retrieval & Notes")
        self.assertIn("Passages are small pieces of a page.", text)
        self.assertNotIn("<", text.replace("<fast>", ""))
        self.assertNotIn("secret", text)
        self.assertNotIn("color: red", text)

    def test_import_adds_a_document_with_passages(self):
        response = self.post("https://example.com/a", lambda url: self.html)
        self.assertEqual(response.status, 200)
        documents = library.list_all(self.config.data_dir)
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]["title"], "Retrieval & Notes")
        self.assertTrue(documents[0]["passages"])
        self.assertIn("Added", response.body)

    def test_failed_load_shows_error_and_keeps_library(self):
        def broken(url):
            raise OSError("no connection")

        response = self.post("https://example.com/a", broken)
        self.assertIn('class="error"', response.body)
        self.assertIn("no connection", response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [])

    def test_bad_address_is_rejected(self):
        response = self.post("file:///etc/passwd", lambda url: self.html)
        self.assertIn('class="error"', response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [])

    def test_error_text_is_escaped(self):
        def broken(url):
            raise OSError("<script>x</script>")

        self.assertNotIn("<script>", self.post("https://example.com/a", broken).body)

    def test_importing_twice_keeps_one_document(self):
        self.post("https://example.com/a", lambda url: self.html)
        self.post("https://example.com/a", lambda url: self.html)
        self.assertEqual(len(library.list_all(self.config.data_dir)), 1)


if __name__ == "__main__":
    unittest.main()
