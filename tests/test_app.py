import contextlib
import io
import tempfile
import types
import unittest
from pathlib import Path

from kit.app import App, Request, Response
from kit.config import Config
from kit.core import store


def make_config(tmp):
    root = Path(tmp)
    return Config(data_dir=root / "data", library_dir=root / "library")


def feature(slug, title, handle, menu=True):
    return types.SimpleNamespace(SLUG=slug, TITLE=title, MENU=menu, ORDER=50, handle=handle)


class AppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = make_config(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, app, path, **query):
        method = query.pop("method", "GET")
        with contextlib.redirect_stderr(io.StringIO()):  # Keep the error tracebacks out of the test output.
            return app.dispatch(Request(method=method, path=path, query=query, config=self.config))

    def test_home_shows_zero_documents_for_an_empty_library(self):
        response = self.get(App(features=[]), "/")
        self.assertEqual(response.status, 200)
        self.assertIn("0 documents", response.body)

    def test_home_shows_the_document_count(self):
        store.save(self.config.data_dir, "library", {"documents": [{"id": "a"}, {"id": "b"}]})
        self.assertIn("2 documents", self.get(App(features=[]), "/").body)

    def test_home_has_ingest_button(self):
        body = self.get(App(features=[]), "/").body
        self.assertIn("Ingest", body)
        self.assertIn("<form method=\"post\"", body)

    def test_post_home_ingests_the_library_folder(self):
        self.config.library_dir.mkdir()
        (self.config.library_dir / "note.md").write_text("# Note\nText.", encoding="utf-8")

        response = self.get(App(features=[]), "/", method="POST")

        self.assertIn("1 documents", response.body)

    def test_menu_has_a_link_to_each_feature(self):
        app = App(features=[feature("tags", "Tags", lambda request: Response(body="tags"))])
        self.assertIn('href="/tags"', self.get(app, "/").body)

    def test_menu_does_not_show_a_hidden_feature(self):
        hidden = feature("passage", "Passage", lambda request: Response(body="x"), menu=False)
        self.assertNotIn('href="/passage"', self.get(App(features=[hidden]), "/").body)

    def test_feature_page_gets_the_request(self):
        def handle(request):
            return Response(body=f"query was {request.query['q']}")

        app = App(features=[feature("search", "Search", handle)])
        self.assertEqual(self.get(app, "/search", q="rag").body, "query was rag")

    def test_unknown_page_gives_404(self):
        response = self.get(App(features=[]), "/nothing")
        self.assertEqual(response.status, 404)
        self.assertIn("Page not found", response.body)

    def test_feature_error_gives_an_error_page(self):
        def broken(request):
            raise RuntimeError("disk full")

        app = App(features=[feature("broken", "Broken", broken)])
        response = self.get(app, "/broken")
        self.assertEqual(response.status, 500)
        self.assertIn("disk full", response.body)
        self.assertEqual(self.get(app, "/").status, 200)

    def test_error_message_is_escaped(self):
        def broken(request):
            raise RuntimeError("<script>bad</script>")

        response = self.get(App(features=[feature("broken", "Broken", broken)]), "/broken")
        self.assertNotIn("<script>", response.body)

    def test_default_app_finds_the_help_feature(self):
        response = self.get(App(), "/help")
        self.assertEqual(response.status, 200)
        self.assertIn("How to add a feature", response.body)

    def test_feature_package_names_do_not_hide_feature_modules(self):
        """C17 adds kit/features/annotations.py. A name in the package must not hide that module."""
        import __future__

        import kit.features

        self.assertNotIsInstance(getattr(kit.features, "annotations", None), __future__._Feature)


if __name__ == "__main__":
    unittest.main()
