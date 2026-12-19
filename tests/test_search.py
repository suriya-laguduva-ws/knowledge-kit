import unittest

from kit.core.search import search


class SearchTest(unittest.TestCase):
    def library(self):
        return {
            "documents": [
                {
                    "id": "a",
                    "title": "Guide",
                    "passages": [
                        {"text": "Retrieval finds relevant passages.", "document_id": "a", "section": "Search", "line": 3},
                        {"text": "The quick brown fox.", "document_id": "a", "section": "", "line": 8},
                    ],
                }
            ]
        }

    def test_empty_query_has_no_results(self):
        self.assertEqual(search("the and", self.library()), [])

    def test_search_is_case_insensitive_and_ranks_matches(self):
        results = search("RETRIEVAL", self.library())
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["document"]["title"], "Guide")
        self.assertGreater(results[0]["score"], 0)

    def test_search_accepts_library_first(self):
        results = search(self.library(), "passages")
        self.assertEqual(len(results), 1)

    def test_limit_and_no_match(self):
        self.assertEqual(search("missing", self.library()), [])
        self.assertEqual(search("retrieval", self.library(), limit=0), [])


if __name__ == "__main__":
    unittest.main()
