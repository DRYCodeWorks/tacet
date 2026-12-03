"""Guard swift/Packaging/source-version.sh, the version a build carries (DRY-2067).

A build of main used to read as the release it followed: same Info.plist
version, same build number, and no `--version`. build-app.sh now writes this
script's answer into the bundle as TacetVersion. A build from a release tag must
stay clean, because the release asset is built that way, and everything else
must say how far past a tag it is.

Each test builds a throwaway repository, with the global and system git config
switched off so a hook or signing setting on the developer's Mac can't interfere.
"""

import os
import plistlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "swift" / "Packaging" / "source-version.sh"
BUILD_APP = REPO / "swift" / "Packaging" / "build-app.sh"

GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}

macos_only = pytest.mark.skipif(sys.platform != "darwin", reason="reads the plist with PlistBuddy")


@pytest.fixture
def repo(tmp_path):
    """A repository with one commit and no tags."""
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q")
    (path / "file.txt").write_text("one\n")
    commit(path, "first")
    return path


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
         *args],
        capture_output=True, text=True, env=GIT_ENV, check=True)
    return proc.stdout.strip()


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def source_version(repo: Path, plist: Path | None = None) -> str:
    args = ["bash", str(SCRIPT), str(repo)] + ([str(plist)] if plist else [])
    proc = subprocess.run(args, capture_output=True, text=True, env=GIT_ENV)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


class TestSourceVersion:
    def test_a_build_from_a_release_tag_is_clean(self, repo):
        git(repo, "tag", "-a", "v0.1.5", "-m", "release")
        assert source_version(repo) == "0.1.5"

    def test_a_build_past_a_tag_says_how_far(self, repo):
        git(repo, "tag", "-a", "v0.1.4", "-m", "release")
        (repo / "file.txt").write_text("two\n")
        commit(repo, "second")
        head = git(repo, "rev-parse", "HEAD")
        version = source_version(repo)
        assert re.fullmatch(r"0\.1\.4-1-g[0-9a-f]{7,}", version), version
        assert head.startswith(version.rsplit("-g", 1)[1])

    def test_uncommitted_changes_are_marked_dirty(self, repo):
        git(repo, "tag", "-a", "v0.1.5", "-m", "release")
        (repo / "file.txt").write_text("edited\n")
        assert source_version(repo) == "0.1.5-dirty"

    def test_an_untracked_file_is_not_dirt(self, repo):
        git(repo, "tag", "-a", "v0.1.5", "-m", "release")
        (repo / "scratch.zip").write_text("build output\n")
        assert source_version(repo) == "0.1.5"

    def test_tags_that_are_not_versions_are_ignored(self, repo):
        git(repo, "tag", "-a", "v0.1.5", "-m", "release")
        (repo / "file.txt").write_text("two\n")
        commit(repo, "second")
        git(repo, "tag", "-a", "nightly", "-m", "not a version")
        assert source_version(repo).startswith("0.1.5-1-g")

    @macos_only
    def test_without_tags_it_falls_back_to_the_plist_version(self, repo, tmp_path):
        plist = tmp_path / "Info.plist"
        plist.write_bytes(plistlib.dumps({"CFBundleShortVersionString": "9.9.9"}))
        assert source_version(repo, plist) == "9.9.9"


def test_build_app_writes_the_version_before_signing():
    # The plist is covered by the signature: writing it after codesign would
    # break the seal, and notarization would reject the bundle after upload.
    text = BUILD_APP.read_text()
    assert "source-version.sh" in text and "Add :TacetVersion" in text
    assert text.index("Add :TacetVersion") < text.index("codesign --force")
