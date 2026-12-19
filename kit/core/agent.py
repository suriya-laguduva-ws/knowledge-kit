"""Run the AI agent command from config.json in headless mode."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from kit.config import Config

PROJECT_DIR = Path(__file__).resolve().parents[2]


class AgentError(Exception):
    """The agent could not give an answer."""


def run_agent(config: Config, prompt: str) -> str:
    """Run the agent with a prompt and return its reply.

    The agent runs in an empty temporary folder, so it does not work on the project files.
    PYTHONPATH points to the project, so that `python -m kit.testing.fake_agent` still works there.
    """
    command, stdin_text = config.command_for(prompt)
    environment = dict(os.environ)
    python_path = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = str(PROJECT_DIR) + (os.pathsep + python_path if python_path else "")

    with tempfile.TemporaryDirectory() as workdir:
        try:
            result = subprocess.run(
                command,
                input=stdin_text,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=workdir,
                env=environment,
                timeout=config.agent_timeout,
            )
        except subprocess.TimeoutExpired:
            raise AgentError(f"The agent did not answer within {config.agent_timeout:g} seconds.") from None
        except OSError as error:
            raise AgentError(f"The agent could not start: {error}") from error

    if result.returncode != 0:
        detail = result.stderr.strip()
        message = f"The agent failed with exit code {result.returncode}."
        raise AgentError(f"{message} {detail}" if detail else message)
    answer = result.stdout.strip()
    if not answer:
        raise AgentError("The agent gave an empty answer.")
    return answer
