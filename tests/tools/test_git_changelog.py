from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple
from unittest import mock

import pytest

from codemagic.tools.git_changelog import GitChangelog


def _run_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


@pytest.fixture()
def git_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Tuple[Path, List[str]]:
    _run_git(tmp_path, "init")
    _run_git(tmp_path, "config", "user.name", "Test Author")
    _run_git(tmp_path, "config", "user.email", "test@example.com")
    _run_git(tmp_path, "config", "commit.gpgsign", "false")

    commits: List[str] = []
    for index, message in enumerate(("Initial commit", "Add feature A", "Fix bug B"), start=1):
        (tmp_path / f"file_{index}.txt").write_text(f"content {index}\n")
        _run_git(tmp_path, "add", f"file_{index}.txt")
        _run_git(tmp_path, "commit", "-m", message)
        commits.append(_run_git(tmp_path, "rev-parse", "HEAD"))

    _run_git(tmp_path, "tag", "v0.1.0", commits[0])
    _run_git(tmp_path, "tag", "-a", "v0.1.0-annotated", commits[0], "-m", "Release 0.1.0")

    monkeypatch.chdir(tmp_path)
    return tmp_path, commits


def _make_tool(previous_commit: Optional[str] = None) -> GitChangelog:
    return GitChangelog(
        previous_commit=previous_commit,
        skip_pattern=re.compile(r"^[Mm]erged? (remote-tracking )?(branch|pull request|in) .*"),
        commit_limit=50,
    )


def test_generate_previous_commit_short_sha(git_repo: Tuple[Path, List[str]]):
    _, commits = git_repo
    tool = _make_tool(previous_commit=commits[0][:7])

    with mock.patch.object(tool, "echo", wraps=tool.echo) as mock_echo:
        tool.generate()

    output = mock_echo.call_args[0][0]
    assert "* Fix bug B" in output
    assert "* Add feature A" in output
    assert "Initial commit" not in output


@pytest.mark.parametrize("tag_name", ["v0.1.0", "v0.1.0-annotated"])
def test_generate_previous_commit_tag(git_repo: Tuple[Path, List[str]], tag_name: str):
    tool = _make_tool(previous_commit=tag_name)

    with mock.patch.object(tool, "echo", wraps=tool.echo) as mock_echo:
        tool.generate()

    output = mock_echo.call_args[0][0]
    assert "* Fix bug B" in output
    assert "* Add feature A" in output
    assert "Initial commit" not in output


def test_generate_previous_commit_full_sha(git_repo: Tuple[Path, List[str]]):
    _, commits = git_repo
    tool = _make_tool(previous_commit=commits[0])

    with mock.patch.object(tool, "echo", wraps=tool.echo) as mock_echo:
        tool.generate()

    output = mock_echo.call_args[0][0]
    assert "* Fix bug B" in output
    assert "* Add feature A" in output
    assert "Initial commit" not in output


def test_generate_previous_commit_unknown_ref(git_repo: Tuple[Path, List[str]]):
    tool = _make_tool(previous_commit="nonexistent-ref-12345")

    with mock.patch.object(tool, "echo", wraps=tool.echo) as mock_echo:
        tool.generate()

    output = mock_echo.call_args[0][0]
    assert "* Fix bug B" in output
    assert "* Add feature A" in output
    assert "* Initial commit" in output
