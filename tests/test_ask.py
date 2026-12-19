import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.core.agent import AgentError, run_agent
from kit.core.ask import build_prompt


class AskTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = Config(data_dir=self.root / "data", library_dir=self.root / "library")
        self.config.library_dir.mkdir()
        self.log = self.root / "prompt.log"
        env = mock.patch.dict(os.environ, {"KIT_FAKE_LOG": str(self.log)})
        env.start()
        self.addCleanup(env.stop)

    def add_document(self, name, content):
        path = self.config.library_dir / name
        path.write_text(content, encoding="utf-8")
        library.add(self.config.data_dir, path)

    def ask(self, question):
        return App().dispatch(Request(path="/ask", query={"q": question}, config=self.config))

    def test_prompt_has_the_question_and_all_five_passages(self):
        for number in range(7):
            self.add_document(f"n{number}.md", f"# Note {number}\nVector retrieval fact number {number}.")
        response = self.ask("What is vector retrieval?")

        prompt = self.log.read_text(encoding="utf-8")
        self.assertIn("What is vector retrieval?", prompt)
        for number in range(1, 6):
            self.assertIn(f"[{number}] ", prompt)
        self.assertNotIn("[6] ", prompt)
        self.assertIn("only", prompt)
        self.assertEqual(prompt.count("Vector retrieval fact number"), 5)
        self.assertIn("This is a fake answer from the fake agent [1].", response.body)

    def test_page_shows_the_answer_and_cited_passages(self):
        self.add_document("rag.md", "# Intro\n\n## Retrieval\nVector retrieval finds passages.")
        body = self.ask("vector retrieval").body
        self.assertIn("fake answer", body)
        self.assertIn("[1]", body)
        self.assertRegex(body, r"\[1\] .+, line \d+")
        self.assertIn("Vector retrieval finds passages.", body)

    def test_no_matches_does_not_run_the_agent(self):
        self.add_document("rag.md", "# RAG\nVector retrieval.")
        body = self.ask("volcano").body
        self.assertIn("Nothing in your library matches this question", body)
        self.assertFalse(self.log.exists())

    def test_empty_question_asks_for_a_question(self):
        self.assertIn("Type a question", self.ask("  ").body)

    def test_agent_failure_shows_an_error(self):
        self.add_document("rag.md", "# RAG\nVector retrieval.")
        with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"}):
            response = self.ask("vector retrieval")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("exit code 3", response.body)

    def test_timeout_shows_an_error(self):
        self.add_document("rag.md", "# RAG\nVector retrieval.")
        self.config.agent_timeout = 0.5
        with mock.patch.dict(os.environ, {"KIT_FAKE_SLEEP": "5"}):
            response = self.ask("vector retrieval")
        self.assertIn('class="error"', response.body)
        self.assertIn("did not answer", response.body)

    def test_text_from_documents_and_the_agent_is_escaped(self):
        self.add_document("rag.md", "# RAG\nVector retrieval <script>alert(1)</script>.")
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": "<b>bold</b> [1]"}):
            body = self.ask("vector retrieval").body
        self.assertNotIn("<script>alert", body)
        self.assertNotIn("<b>bold</b>", body)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", body)

    def test_agent_runs_outside_the_project_folder(self):
        reply = self.root / "cwd.txt"
        config = Config(
            agent_command=["{python}", "-c", f"import os, kit; open(r'{reply}', 'w').write(os.getcwd()); print('ok')"]
        )
        self.assertEqual(run_agent(config, "hello"), "ok")
        cwd = Path(reply.read_text(encoding="utf-8")).resolve()
        self.assertNotEqual(cwd, Path.cwd().resolve())
        self.assertEqual(list(cwd.parent.glob("kit")), [])

    def test_missing_agent_command_is_an_agent_error(self):
        with self.assertRaises(AgentError):
            run_agent(Config(agent_command=["no-such-program-kit"]), "hello")

    def test_prompt_numbers_passages_from_one(self):
        passages = [{"passage": "alpha"}, {"passage": "beta"}]
        prompt = build_prompt("q?", passages)
        self.assertIn("[1] alpha", prompt)
        self.assertIn("[2] beta", prompt)


if __name__ == "__main__":
    unittest.main()
