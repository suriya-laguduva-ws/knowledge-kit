# Knowledge Kit: context for coding agents

Knowledge Kit is a personal knowledge tool with RAG. It is a local web app in Python 3.10 or later, standard library only. Do not add dependencies. Lint settings (ruff, line length 120) are in `pyproject.toml`.

## Commands

- Run the tests: `python -m unittest`
- Start the app: `python -m kit` (use `--port 8001` if port 8000 is busy)
- Check the harness by tier: `python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze`

## Folders

| Folder | Contents |
|---|---|
| `kit/core/` | Core logic: passages, library, search, store |
| `kit/features/` | One module for each feature page. The app finds them automatically. |
| `kit/testing/` | The fake agent for tests |
| `harness/` | The level 8 harness that gives backlog cards to headless agents |
| `library/` | User documents. `library/workshop/` has sample documents. |
| `data/` | App data. Git does not track it. |
| `tests/` | One test file for each card |
| `workbook/`, `slides/` | Workshop material. Do not change it for a card. |

## Conventions (from BACKLOG.md)

The backlog has 50 cards. Each card has a size, a "Parallel safe" flag, a level and the cards it needs. Do not start a card before its needs are complete.

1. Core logic is in `kit/core/`. Each feature is one module, `kit/features/<slug>.py`. In the module name, use `_` in place of `-` (for example `import_url.py` for `import-url`). The app adds each feature module to the menu automatically.
2. A feature page is at `/<slug>`.
3. A feature keeps its data in `data/<slug>.json`. The library is in `data/library.json`. Only the core changes the library file.
4. Each card names one test file in its "Tests" line. Use that exact name. All tests must pass before a card is complete. The harness finds complete cards from these files.
5. Tests do not use the network. Use saved files in `tests/fixtures/` (make the folder if it does not exist).
6. Tests do not use a real AI agent. Use the fake agent (`kit/testing/fake_agent.py`).
7. Pages escape all text from documents and from the AI before they show it.
8. An error shows a message on the page. An error does not stop the app.
9. A parallel-safe card changes only its own module, its own tests and its own data file. It does not change another feature's module or an existing core module. If a card needs that, it is not parallel safe. Do it alone.
10. When a user removes a document, each feature keeps its own data for that document but does not show it. If the document is added again, the data comes back.

Card size: S is one function or one simple page. M is a page with logic and stored data. L is several parts, or an AI step that the app must parse.
