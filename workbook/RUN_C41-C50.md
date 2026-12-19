# Orchestrator run: cards C41 to C50

Each card was done by one worker sub-agent in its own git worktree. The orchestrator ran the tests in the worktree, committed, merged with `--no-ff` into `feat/learning`, and ran the tests again. Final suite: 152 tests, all pass.

The workers wrote `report-Cxx.md` files, but `.gitignore` ignores `report-*.md` and they were deleted with the worktrees. This file is rebuilt from the workers' final summaries.

| Card | Page | Module | Test file |
|---|---|---|---|
| C41 recent | `/recent` | `kit/features/recent.py` | `tests/test_recent.py` |
| C42 reading-time | `/reading-time` | `kit/features/reading_time.py` | `tests/test_reading_time.py` |
| C43 phrase | `/phrase` | `kit/features/phrase.py` | `tests/test_phrase.py` |
| C44 urls | `/urls` | `kit/features/urls.py` | `tests/test_urls.py` |
| C45 todos | `/todos` | `kit/features/todos.py` | `tests/test_todos.py` |
| C46 questions | `/questions` | `kit/features/questions.py` | `tests/test_questions.py` |
| C47 timeline | `/timeline` | `kit/features/timeline.py` | `tests/test_timeline.py` |
| C48 quotes | `/quotes` | `kit/features/quotes.py` | `tests/test_quotes.py` |
| C49 acronyms | `/acronyms` | `kit/features/acronyms.py` | `tests/test_acronyms.py` |
| C50 code-blocks | `/code-blocks` | `kit/features/code_blocks.py` | `tests/test_code_blocks.py` |

No card writes a `data/<slug>.json`. Each page is computed from the library at request time.

## Defaults the workers chose

The cards did not say these. Check them if one matters to you.

- **C41:** a row with a missing file sorts after rows that have a file. Time is local, `YYYY-MM-DD HH:MM:SS`. Ties sort by title, then id.
- **C42:** words are counted from the document file, falling back to passages if the file cannot be read. The library total is computed from the total word count, not from the sum of each document's rounded minutes. Menu order 90.
- **C43:** the match count is passages, not occurrences, so it reads "1 matches" for one match. Passages overlap, so a phrase near a boundary can appear in two adjacent passages. Menu order 90.
- **C44:** trailing punctuation (`.,;:!?*_`) is stripped from a bare address. A repeated address shows the first non-empty markdown text, with `(xN)`. Menu order 90.
- **C45:** a `- [x]` line that also contains `TODO:` counts as done and is hidden. Menu order 90.
- **C46:** only fenced blocks count as code, not 4-space indented ones. Duplicates are compared exactly after whitespace normalisation (case matters). Menu order 85.
- **C47:** lines come from the source file, falling back to passages. A date inside a longer digit run, such as `12026-01-01`, is ignored.
- **C48:** only `#`-style headings count as "the heading above". A `>` line with no following space still counts as a quote line. Documents are listed sorted by title. Quotes inside code fences are skipped.
- **C49:** text comes from the source file, falling back to passages. The long form is the shortest run of words before `(ACR)` whose initials spell the acronym. Words like "of" and "the" may be skipped. The first definition found wins.
- **C50:** only fences of three or more backticks count, so `~~~` is ignored. An unclosed block runs to the end of the document. Groups are sorted by language, with "text" last.

## Test history

- C48's worker had one failing test in its first run (a wrong expected title in its own new test). It fixed it and re-ran only `tests.test_quotes`. The orchestrator's full run in the worktree passed (118 tests).
