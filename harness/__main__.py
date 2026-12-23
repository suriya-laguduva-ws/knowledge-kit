"""The level 8 harness: python -m harness --cards C09,C10 --parallel 3 --retry

SKELETON. Give workbook/HARNESS_SPEC.md and this file to your agent, and let it complete each TODO.
Check each tier: python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path

from harness.cards import Card, read_cards, read_conventions

PROJECT_ROOT = Path(__file__).resolve().parents[1]  # Put this on PYTHONPATH for the agent (the fake coder needs it).
WORK = ".harness"
FAKE_CODER = ["{python}", "-m", "harness.fake_coder"]
RETRY_MARK = "The tests failed"
FAKE_REFUSED = (
    "harness_command in config.json runs the fake coder. The fake coder writes only an empty test,\n"
    "so each card would PASS with no feature code. Put your agent command in harness_command\n"
    "(level 8, step 3), and commit it. The checks use --fake. Do not use it for real cards."
)


@dataclass
class Result:
    card_id: str
    result: str = "FAIL"  # PASS, FAIL or BLOCKED
    tries: int = 0
    seconds: float = 0.0
    reason: str = ""


def git(folder, *args) -> subprocess.CompletedProcess:
    _r = subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=False)
    return _r


def load_settings(root: Path) -> tuple[list[str], float]:
    path = root / "config.json"
    values = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return list(values.get("harness_command", FAKE_CODER)), float(values.get("harness_timeout", 900))


def select(cards: list[Card], root: Path, ids: list[str], next_n: int) -> list[Card]:
    """The cards that the user names (ValueError for an unknown id). With no ids, the next N
    parallel-safe cards that are not complete."""
    by_id = {card.id: card for card in cards}
    unknown = [card_id for card_id in ids if card_id not in by_id]
    if unknown:
        raise ValueError(f"Unknown card: {', '.join(unknown)}")
    if ids:
        return [by_id[card_id] for card_id in ids]
    return [card for card in cards if card.parallel_safe and not is_complete(root, card)][: max(0, next_n)]

def build_prompt(card: Card, conventions: str, failure: str | None = None) -> str:
    """The prompt in workbook/HARNESS_SPEC.md. A retry adds RETRY_MARK and the failure output."""
    parts = [
        f"Complete the backlog card {card.id} in the current folder.",
        conventions,
        card.text,
        (
            f"Write the test file that the card names ({card.test_file}). Run `python -m unittest` and make all "
            "tests pass. Do not run git commands. Do not change files outside the current folder."
        ),
    ]
    if failure is not None:
        parts.append(f"{RETRY_MARK}. Fix the code and the tests. This is the output:\n\n{failure[-6000:]}")
    return "\n\n".join(part for part in parts if part)


def run_agent(command: list[str], timeout: float, prompt: str, workspace: Path) -> tuple[bool, str]:
    """Run the agent command in the workspace, with the time limit. Return (ok, output)."""
    words = [word.replace("{python}", sys.executable) for word in command]
    use_stdin = not any("{prompt}" in word for word in words)
    words = [word.replace("{prompt}", prompt) for word in words]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(PROJECT_ROOT), os.environ.get("PYTHONPATH")]))}
    try:
        done = subprocess.run(
            words,
            cwd=workspace,
            input=prompt if use_stdin else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"The agent did not finish in {timeout:g} seconds."
    except OSError as error:
        return False, f"The agent did not start: {error}"
    return done.returncode == 0, done.stdout + done.stderr


def run_tests(folder: Path, test_file: str | None) -> tuple[bool, str]:
    """Fail if the test file is missing. Else run python -m unittest in the folder."""
    if not test_file or not (folder / test_file).is_file():
        return False, f"The test file {test_file} does not exist."
    done = subprocess.run(
        [sys.executable, "-m", "unittest"],
        cwd=folder,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return done.returncode == 0, done.stdout + done.stderr


def make_workspace(root: Path, card: Card) -> Path:
    """A git worktree in .harness/<card id> on a new branch harness/<card id>."""
    path = root / WORK / card.id
    done = git(root, "worktree", "add", "-q", "-b", f"harness/{card.id}", str(path), "HEAD")
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or done.stdout.strip())
    return path


def remove_workspace(root: Path, card: Card) -> None:
    """Remove the worktree and the card branch."""
    folder = root / WORK / card.id
    git(root, "worktree", "remove", "--force", str(folder))
    if folder.exists():
        git(root, "worktree", "prune")
    git(root, "branch", "-D", f"harness/{card.id}")


def integrate(root: Path, card: Card) -> tuple[bool, str]:
    """Merge the card branch and run the tests again. Cancel the merge if either fails."""
    merged = git(root, "merge", "--no-ff", "--no-commit", f"harness/{card.id}")
    if merged.returncode != 0:
        git(root, "merge", "--abort")
        return False, "merge conflict"
    ok, output = run_tests(root, card.test_file)
    if not ok:
        git(root, "merge", "--abort")
        return False, "tests fail after merge"
    committed = git(root, "commit", "-q", "-m", f"Merge {card.id} {card.slug}")
    if committed.returncode != 0:
        git(root, "merge", "--abort")
        return False, "merge commit failed"
    return True, output


def work(root: Path, card: Card, conventions: str, command: list[str], timeout: float, retry: bool) -> tuple[str, int]:
    """Workspace, agent, tests and commit. Return (reason for a failure or "" for success, number of tries)."""
    try:
        workspace = make_workspace(root, card)
    except RuntimeError as error:
        return f"no workspace: {error}", 0
    failure = None
    for tries in range(1, 3 if retry else 2):
        ok, output = run_agent(command, timeout, build_prompt(card, conventions, failure), workspace)
        if not ok:
            return "agent failed: " + (output.strip().splitlines() or ["no output"])[-1], tries
        ok, output = run_tests(workspace, card.test_file)
        if ok:
            break
        failure = output
    else:
        return "tests fail", tries
    git(workspace, "add", "-A")
    if git(workspace, "commit", "-q", "-m", f"{card.id} {card.slug}").returncode != 0:
        return "nothing to commit", tries
    return "", tries


def is_complete(root: Path, card: Card) -> bool:
    return bool(card.test_file) and (root / card.test_file).is_file()


def run(root: Path, selected, cards, conventions, parallel: int, retry: bool) -> list[Result]:
    """Up to `parallel` agents work at the same time. A card starts when its needs are complete.
    Integration happens in this thread, one card at a time. A card whose needs cannot complete is BLOCKED.
    With `retry`, a card whose tests fail gets one more agent run with the test output."""
    command, timeout = load_settings(root)
    by_id = {card.id: card for card in cards}
    results: dict[str, Result] = {}
    pending = list(selected)
    running: dict = {}

    def block(card: Card, reason: str) -> None:
        pending.remove(card)
        results[card.id] = Result(card.id, "BLOCKED", 0, 0.0, reason)

    with ThreadPoolExecutor(max_workers=parallel) as pool, ThreadPoolExecutor(max_workers=parallel) as cleaner:
        while pending or running:
            started = False
            for card in list(pending):
                waiting = False
                for need in card.needs:
                    if need in results and results[need].result == "PASS":
                        continue
                    if need in results:
                        block(card, f"needs {need}")
                        break
                    if need in by_id and is_complete(root, by_id[need]):
                        continue
                    if need in by_id and any(need == other.id for other in selected):
                        waiting = True
                        continue
                    block(card, f"needs {need}")
                    break
                else:
                    if waiting or len(running) >= parallel:
                        continue
                    pending.remove(card)
                    future = pool.submit(work, root, card, conventions, command, timeout, retry)
                    running[future] = (card, time.monotonic())
                    started = True
            if not running:
                if pending and not started:
                    for card in list(pending):
                        block(card, "needs " + ", ".join(card.needs))
                continue
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                card, began = running.pop(future)
                result = Result(card.id, "FAIL", 1)
                try:
                    result.reason, result.tries = future.result()
                    if not result.reason:
                        ok, message = integrate(root, card)
                        if ok:
                            result.result = "PASS"
                        else:
                            result.reason = message
                except Exception as error:  # noqa: BLE001 - a crashed card must not stop the others
                    result.reason = f"error: {error}"
                result.seconds = time.monotonic() - began
                cleaner.submit(remove_workspace, root, card)
                results[card.id] = result
    return [results[card.id] for card in selected]


def report_text(results: list[Result]) -> str:
    lines = ["Card  Result   Tries  Seconds  Reason"]
    for r in results:
        lines.append(f"{r.card_id:<5} {r.result:<8} {r.tries:<6} {r.seconds:<8.0f} {r.reason}".rstrip())
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m harness", description="Do backlog cards with headless agents.")
    parser.add_argument("--cards", default="", help="card ids, separated by commas")
    parser.add_argument("--next", type=int, default=5, help="with no --cards, the number of cards to select")
    parser.add_argument("--parallel", type=int, default=1, help="the maximum number of agents at the same time")
    parser.add_argument("--retry", action="store_true", help="retry a failed card one time with the test output")
    parser.add_argument("--backlog", default="BACKLOG.md", help="the backlog file")
    parser.add_argument("--fake", action="store_true", help="use the fake coder. Only for the checks.")
    args = parser.parse_args(argv)

    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip() or ".")
    command, _ = load_settings(root)
    if not args.fake and any("harness.fake_coder" in word for word in command):
        print(FAKE_REFUSED)
        return 2
    if git(root, 'status', '--porcelain').stdout.strip():
        print('The working tree has changes that are not committed. Commit or stash them first.')
        return 2

    cards = read_cards(root / args.backlog)
    ids = [part.strip() for part in args.cards.split(",") if part.strip()]
    try:
        selected = select(cards, root, ids, args.next)
    except ValueError as error:
        print(error)
        return 2

    results = run(root, selected, cards, read_conventions(root / args.backlog), max(1, args.parallel), args.retry)
    table = report_text(results)
    (root / WORK).mkdir(exist_ok=True)
    (root / WORK / "report.md").write_text(f"# Harness report\n\n```text\n{table}\n```\n", encoding="utf-8")
    print(table)
    return 0 if all(result.result == "PASS" for result in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
