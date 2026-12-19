# Knowledge Kit

Knowledge Kit is a personal knowledge tool with RAG (retrieval-augmented generation). You put your notes into a library. The tool finds the passages that answer your question. Then your own AI agent writes an answer that cites those passages.

This is the capstone project for the workshop "A 2-Hour Speedrun of Yegge's 8 Levels of Agentic Coding". You build it one card at a time, at each level. After the workshop, you keep it and use it on your own notes.

- It is a local web app. It runs on your computer and opens in your browser.
- It uses Python 3.10 or later, standard library only. You do not install packages.
- It works with any AI provider, or a local model, that can run in headless mode.

## Start the app

1. Clone this repository.
2. In the repository folder, run:

   ```bash
   python -m kit
   ```

3. Open http://localhost:8000 in your browser.

If port 8000 is in use, run `python -m kit --port 8001`.

Put UTF-8 `.md` or `.txt` notes in `library/` or its subfolders, then click **Ingest** on the home page.
The count updates after ingestion. Clicking **Ingest** again updates existing entries without creating duplicates.

## Run the tests

```bash
python -m unittest
```

In the starting state, the tests for card C01 fail. This is correct. Card C01 is your first task, at level 1.

## Configure your AI agent

The app sends each question to your agent in headless mode. Headless mode means that a script starts the agent with a prompt, and the agent replies with no interactive input.

Edit `agent_command` in `config.json`:

- Write the command as a list of words.
- Write `{prompt}` where the prompt goes. If there is no `{prompt}`, the app sends the prompt on standard input.
- `{python}` is the Python that runs the app.

The default command is the fake agent, `kit/testing/fake_agent.py`. It gives a fixed reply. The tests always use the fake agent.

## The levels

[LEVELS.md](LEVELS.md) is the workshop handout. It is the contents page of the workbook, with one page for each level in [workbook/](workbook/). Before the workshop, install [the tools](workbook/tools.md). Each level page gives the steps and the commands for the workshop, the signal that you are ready for the next level, and exercises to try after the workshop. Read it in the Markdown preview of your IDE, so that the links between the pages work. In VS Code, press `Cmd+Shift+V` on macOS, or `Ctrl+Shift+V` on Windows and Linux.

## The slides

The workshop slides are now in [slides/](slides/). They are HTML pages, with no install.

1. Open `slides/index.html` in Chrome or Safari.
2. Click the slide once.
3. Press the Right arrow or PageDown for the next slide, and the Left arrow or PageUp for the previous slide.

A USB clicker also works. Press `N` to show or hide the speaker notes. If the clicker does not move the slides, open `slides/keytest.html` and press the clicker buttons. The page shows the keys that the clicker sends.

## The backlog

[BACKLOG.md](BACKLOG.md) has 50 cards. Each card has a size, a "Parallel safe" flag, a level and the cards that it needs. Read the conventions at the top of the backlog before you start a card. The Help page in the app tells you how to add a feature.

## Project layout

| Folder | Contents |
|---|---|
| `kit/core/` | The core logic: passages, library, search, answers |
| `kit/features/` | One module for each feature page. The app finds them automatically. |
| `kit/testing/` | The fake agent for tests |
| `library/` | Your documents. `library/workshop/` has 20 sample documents about the workshop. |
| `data/` | The app data. Git does not track this folder. |
| `tests/` | One test file for each card |
| `slides/` | The workshop slides |

## Checkpoints

A checkpoint is a branch with a complete solution for each level: `solution/L1` to `solution/L8`. If you fall behind, start the next level from a checkpoint. Your own work stays on your old branch. More detail is in [workbook/start.md](workbook/start.md#checkpoints).

Caution: Commit your work before you change to a checkpoint.

```bash
git fetch origin
git switch -c from-L3 origin/solution/L3
git restore --source origin/main LEVELS.md workbook
```

The checkpoints show one possible answer for each card. Your answer can be different.

## Level 8: the harness

At level 8, your agent completes the harness in `harness/`. The harness gives backlog cards to headless agents, keeps only the results that pass the tests, and reports. Read [workbook/HARNESS_SPEC.md](workbook/HARNESS_SPEC.md) first.

Check the harness one tier at a time (Bronze, Silver, Gold):

```bash
python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze
```

Then put your coding agent's headless command in `harness_command` in `config.json`. Commit your work. Run one line for each tier that you complete, in this order:

```bash
python -m harness --cards C19,C20,C21                   # Bronze
python -m harness --cards C22,C23,C24,C25 --parallel 3  # Silver
python -m harness --cards C26 --retry                   # Gold
```

The harness does each card that you name, also a card that is complete. So the 3 lines do not share a card. `--next N` does the first N parallel-safe cards that are not complete, in the order of the backlog. It needs Silver. From the `solution/L8` checkpoint, it selects C33, C34 and C35 first.

The checkpoint `solution/L8` has one possible answer.

## Privacy

Your documents stay on your computer. When you ask a question, the app sends the question and the best passages to your AI provider. If your notes are private, use a local model, or do not put those notes into the library.

## Licence

MIT. See [LICENSE](LICENSE).
