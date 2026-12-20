# /// script
# requires-python = ">=3.12"
# dependencies = ["cyclopts", "rich", "pytest"]
# ///
"""Tests for bin/aoc's logic. Run: uv run --script bin/test_aoc.py"""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from rich.console import Console

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))  # aoc imports extract
loader = importlib.machinery.SourceFileLoader("aoc", str(HERE / "aoc"))
aoc = importlib.util.module_from_spec(importlib.util.spec_from_loader("aoc", loader))
loader.exec_module(aoc)


class Context(dict):
    """What cyclopts gives a completer: the arguments typed so far and the word at the cursor."""

    def __init__(self, typed: dict, incomplete: str):
        super().__init__(typed)
        self.incomplete = incomplete


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(aoc, "ROOT", tmp_path)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def put(root: Path, path: str, text: str = "") -> Path:
    f = root / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    return f


def test_tokens(repo):
    assert aoc.parse("2022/12a") == aoc.Spec(2022, 12, "a", None)
    assert aoc.parse("2022/3.rs") == aoc.Spec(2022, 3, None, "rs")
    assert aoc.parse("2024/") == aoc.parse("2024") == aoc.Spec(2024, None, None, None)
    assert aoc.parse("2022/12/a.rs") == aoc.Spec(2022, 12, "a", "rs")
    assert aoc.parse("2022/12/a") == aoc.Spec(2022, 12, "a", None)
    assert aoc.parse("3/b") == aoc.parse("3b")
    for bad in ("12x", "2024/26", "2024/25b", "2024/25/b", "2024/3/4", "2024a", "123", "3.cobol"):
        with pytest.raises(SystemExit):
            aoc.parse(bad)


def test_paths_and_cwd(repo, monkeypatch):
    put(repo, "2024/day12/a.rs")
    assert aoc.parse("2024/day12/a.rs") == aoc.Spec(2024, 12, "a", "rs")
    assert aoc.parse(".") == aoc.Spec()  # the root: every year
    monkeypatch.chdir(repo / "2024/day12")
    assert aoc.parse(".") == aoc.Spec(2024, 12)
    assert aoc.parse(None) == aoc.Spec(2024, 12)
    assert aoc.parse("b") == aoc.Spec(2024, 12, "b", None)
    assert aoc.parse("2022/3") == aoc.Spec(2022, 3)
    monkeypatch.chdir(repo)
    assert aoc.parse("2026/day07/b.py") == aoc.Spec(2026, 7, "b", "py")  # not scaffolded yet
    with pytest.raises(SystemExit):
        aoc.resolve("2025/12b")
    put(repo, "2025/day12/a.ans", "input 3\n")
    with pytest.raises(SystemExit):
        aoc.resolve("2025/b")  # the current part is 2025/12a, which has no b


def test_select(repo, monkeypatch):
    for f in ("2024/day01/a.py", "2024/day01/b.py", "2024/day01/a.rs", "2025/day03/a.py"):
        put(repo, f)
    names = lambda sols: [str(s) for s in sols]
    assert names(aoc.select(aoc.parse("2024/1a"), True)) == ["2024/1a.py", "2024/1a.rs"]
    assert names(aoc.select(aoc.parse("."), True)) == ["2024/1a.py", "2024/1a.rs", "2024/1b.py", "2025/3a.py"]
    monkeypatch.chdir(repo / "2024")
    assert names(aoc.select(aoc.parse(None), False)) in (["2024/1a.py"], ["2024/1a.rs"], ["2024/1b.py"])


def test_ans(repo):
    part = aoc.Part(2024, 11, "a")
    put(repo, "2024/day11/a.ans", "# a comment\ninput  blinks=25\n\nexample blinks=1 7\nexample2 ?\n# wrong 12 too high\n")
    lines, comments = aoc.read_ans(part)
    assert [(l.name, l.params, l.want) for l in lines] == [
        ("input", {"blinks": "25"}, None),
        ("example", {"blinks": "1"}, "7"),
        ("example2", {}, "?"),
    ]
    assert lines[1].label == "example blinks=1"
    assert comments == ["# a comment", "# wrong 12 too high"]
    assert not aoc.solved(part)
    aoc.record(part, "183435")
    assert aoc.solved(part) and "input  blinks=25  183435" in part.ans.read_text()
    aoc.record(part, "999")  # never overwrites an accepted answer
    assert "999" not in part.ans.read_text()
    aoc.record(aoc.Part(2024, 12, "a"), "5")  # a day without a folder yet
    assert (repo / "2024/day12/a.ans").read_text() == "input  5\n"


def test_refusal(repo):
    part = aoc.Part(2024, 11, "a")
    put(repo, "2024/day11/a.ans", "# wrong 1200 too high\n")
    assert aoc.refusal(part, "12 34") == [("not one word", "w")]
    assert aoc.refusal(part, "1300")[1] == ("was too high", "w")
    assert aoc.refusal(part, "1100") is None
    aoc.record(part, "1100")
    assert aoc.refusal(part, "1100") == [("2024/11a", "v"), ("is solved", "w")]


def test_targets_are_optional(repo, monkeypatch):
    put(repo, "2026/day05/a.ans", "input 1\n")
    put(repo, "2024/day11/b.py")
    calls = []
    monkeypatch.setattr(aoc, "require_unlocked", lambda: None)
    monkeypatch.setattr(aoc, "default_year", lambda: 2026)
    monkeypatch.setattr(aoc, "get", lambda ui, year, day: calls.append(f"get {year}/{day}"))
    monkeypatch.setattr(aoc, "extract", lambda ui, part, asked: calls.append(f"extract {part}"))
    monkeypatch.setattr(aoc, "submit", lambda ui, part, answer: calls.append(f"submit {part} {answer}"))
    aoc.get_command()  # the current part
    aoc.extract_command()
    aoc.get_command("2024/11")
    aoc.submit_command("2024/day11/b.py", "7")
    assert calls == ["get 2026/5", "extract 2026/5b", "get 2024/11", "submit 2024/11b 7"]


def test_submit_asks_before_sending_a_computed_answer(repo, monkeypatch):
    put(repo, "2024/day11/b.py")
    put(repo, "2024/day11/input.txt")
    terminal = aoc.UI(Console(file=io.StringIO(), force_terminal=True))
    ran, sent, reply = [], [], [False]
    monkeypatch.setattr(aoc, "require_unlocked", lambda: None)
    monkeypatch.setattr(aoc, "install", lambda year: None)
    monkeypatch.setattr(aoc, "execute", lambda sol, *args: ran.append(str(sol)) or aoc.Result(0, "9", 2, ""))
    monkeypatch.setattr(aoc, "submit", lambda ui, part, answer: sent.append(f"{part} {answer}"))
    monkeypatch.setattr(aoc, "UI", lambda: terminal)
    monkeypatch.setattr(terminal, "ask", lambda *args: reply[0])
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: False))
    assert aoc.submit_command() == 1 and (ran, sent) == ([], [])  # nobody to ask
    terminal.bad = False
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: True))
    assert aoc.submit_command() == 0 and (ran, sent) == (["2024/11b.py"], [])
    reply[0] = True
    assert aoc.submit_command() == 0 and sent == ["2024/11b 9"]


def test_lists_examples(tmp_path):
    ans = tmp_path / "a.ans"
    for text, want in (("input  5\n# wrong 7 too low\n", False), ("# no examples\n", True), ("example 3\n", True)):
        ans.write_text(text)
        assert aoc.extraction.lists_examples(ans) is want


def test_plan_without_input(repo):
    put(repo, "2024/day11/a.ans", "input  blinks=25\nexample 7\n")
    p = aoc.plan(aoc.Sol(aoc.Part(2024, 11, "a"), "py"), "input")
    assert (p.lines, p.missing, p.note) == ([], True, [("no", "w"), ("input.txt", "v")])


def test_plan_path(repo):
    put(repo, "2024/day11/a.ans", "input  blinks=25 5\nexample blinks=1 7\nexample blinks=2 9\n")
    put(repo, "2024/day11/example.txt", "1\n")
    big = put(repo, "tests/Big one.txt", "2\n").resolve()
    a, b = (aoc.Sol(aoc.Part(2024, 11, p), "py") for p in "ab")
    for sol in (a, b):  # the same file for every target; parameters come from the shell, as for stdin
        p = aoc.plan(sol, "tests/Big one.txt")
        assert [(l.label, l.file, l.want) for l in p.lines] == [("tests/Big one.txt", big, None)]
        assert not p.missing
    # The day's own example is checked as if it were named.
    assert [l.label for l in aoc.plan(a, "2024/day11/example.txt").lines] == ["example blinks=1", "example blinks=2"]
    assert [l.want for l in aoc.plan(b, "2024/day11/example.txt").lines] == [None]
    with pytest.raises(SystemExit):
        aoc.plan(a, "tests/nope.txt")


def test_shell_parameters_win(repo, monkeypatch):
    put(repo, "2024/day11/a.ans", "input blinks=25 5\nexample blinks=1 7\nexample2 blinks=6 22\nexample2 blinks=25 55\n")
    put(repo, "2024/day11/input.txt")
    sol = aoc.Sol(aoc.Part(2024, 11, "a"), "py")
    runs = lambda name=None: [(l.label, l.want, l.was) for l in aoc.plan(sol, name).lines]
    monkeypatch.delitem(aoc.ENV, "blinks", raising=False)
    assert runs("example2") == [("example2 blinks=6", "22", []), ("example2 blinks=25", "55", [])]
    monkeypatch.setitem(aoc.ENV, "blinks", "42")  # unchecked, and the same run only once
    assert runs() == [("example blinks=42", None, ["blinks=1"]), ("example2 blinks=42", None, ["blinks=6", "blinks=25"])]
    monkeypatch.setitem(aoc.ENV, "blinks", "25")  # a value the .ans has keeps its answer
    assert runs("example2") == [("example2 blinks=25", "55", [])]
    assert runs("input") == [("input blinks=25", "5", [])]
    put(repo, "2024/day11/a.ans", "input 5\nexample blinks=1 7\n")  # also where a line leaves it out
    assert runs("input") == [("input blinks=25", None, ["no blinks"])]


def test_overridden_answers_are_not_sent(repo, monkeypatch):
    put(repo, "2024/day11/a.ans", "input blinks=25\nexample2 blinks=6 22\n")
    put(repo, "2024/day11/input.txt")
    put(repo, "2024/day11/example2.txt")
    put(repo, "2024/day11/a.py")
    sol, out, offered = aoc.Sol(aoc.Part(2024, 11, "a"), "py"), io.StringIO(), []
    monkeypatch.setattr(aoc, "install", lambda year: None)
    monkeypatch.setattr(aoc, "execute", lambda *args: aoc.Result(0, "9", 1, ""))
    monkeypatch.setattr(aoc, "offer", lambda ui, part, answer: offered.append(answer))
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: True))
    terminal = aoc.UI(Console(file=io.StringIO(), force_terminal=True))
    plain = aoc.UI(Console(file=out, highlight=False))
    monkeypatch.setattr(aoc, "UI", lambda: terminal)

    monkeypatch.delitem(aoc.ENV, "blinks", raising=False)
    aoc.run("2024/11a", "input")
    assert offered == ["9"] and aoc.answer_of(plain, sol) == "9"
    monkeypatch.setitem(aoc.ENV, "blinks", "42")
    aoc.run("2024/11a", "input")
    assert offered == ["9"] and aoc.answer_of(plain, sol) is None and plain.bad
    aoc.run_line(plain, sol, aoc.plan(sol, None).lines[0], False, None)
    text = " ".join(out.getvalue().split())
    assert "! run input blinks=42 not sent overrides blinks=25 in a.ans" in text
    assert "? run example2 blinks=42 9 overrides blinks=6 in a.ans" in text


def test_run_downloads_only_what_is_missing(repo, monkeypatch):
    article, calls = '<article class="day-desc">', []
    put(repo, "2026/day07/a.py")
    put(repo, "2026/day07/b.py")
    put(repo, "2026/day07/puzzle.html", article)
    monkeypatch.setattr(aoc, "get", lambda ui, year, day: calls.append("get") or True)
    monkeypatch.setattr(aoc, "extract", lambda ui, part: calls.append("extract"))
    monkeypatch.setattr(aoc, "stdin_piped", lambda: False)

    def run(*args) -> list[str]:
        calls.clear()
        aoc.run(*args)
        return list(calls)

    assert run("2026/7a", "input") == ["get"]
    assert run("2026/7a", None) == ["get", "extract"]
    put(repo, "2026/day07/input.txt")
    assert run("2026/7a", None) == ["extract"]  # still no examples, but nothing to ask AoC for
    put(repo, "2026/day07/a.ans", "input 1\n")
    assert run("2026/7b", None) == ["get", "extract"]  # the page does not show b yet
    put(repo, "2026/day07/puzzle.html", article * 2)
    assert run("2026/7b", None) == ["extract"]


def test_complete_input(repo):
    put(repo, "2024/day11/a.py")
    put(repo, "2024/day11/example.txt")
    put(repo, "tests/big.txt")
    complete = lambda word: aoc.complete_input(Context({"target": SimpleNamespace(raw="2024/11a")}, word))
    assert complete("") == ["example", "input"]  # names only, until a path is begun
    assert complete("ex") == ["example"]
    assert complete("te") == ["tests/"]
    assert complete("tests/") == ["tests/big.txt"]


def test_extract_needs_claude_only_when_asked(repo, monkeypatch):
    put(repo, "2026/day07/puzzle.html", '<article class="day-desc"><pre><code>1\n</code></pre></article>')
    part, path = aoc.Part(2026, 7, "a"), repo / "path"
    path.mkdir()
    monkeypatch.setenv("PATH", str(path))
    monkeypatch.delenv("AOC_EXTRACT", raising=False)

    def extract(**kw) -> tuple[bool, str]:
        out = io.StringIO()
        ui = aoc.UI(Console(file=out, highlight=False))
        with contextlib.suppress(aoc.Problem):
            aoc.extract(ui, part, **kw)
        return ui.bad, " ".join(out.getvalue().split())

    assert extract() == (False, "· extract 2026/7 skipped claude not found")
    assert extract(asked=True) == (True, "! extract 2026/7 failed claude not found")
    claude = put(repo, "path/claude", '#!/bin/sh\necho \'{"is_error": true, "result": "Not logged in"}\'\nexit 1\n')
    claude.chmod(0o755)
    assert extract() == (False, "· extract 2026/7 skipped Not logged in")
    claude.write_text("#!/bin/sh\necho one >&2\necho no network >&2\nexit 1\n")
    assert extract() == (False, "· extract 2026/7 skipped no network")
    for reply in ("{}", "oops"):  # a success without a result
        claude.write_text(f"#!/bin/sh\necho '{reply}'\n")
        assert extract() == (False, "· extract 2026/7 skipped no result from claude")
    claude.write_text("#!/bin/sh\ntouch asked\n")
    monkeypatch.setenv("AOC_EXTRACT", "no")  # never asks Claude, not even when told to
    assert extract() == (False, "· extract 2026/7 skipped off, see aoc setup")
    assert extract(asked=True) == (True, "! extract 2026/7 failed off, see aoc setup")
    assert not part.ans.exists()


def test_set_local(repo):
    f = repo / "mise.local.toml"
    aoc.set_local("AOC_COOKIE", "abc")
    assert tomllib.loads(f.read_text()) == {"env": {"AOC_COOKIE": "abc"}}
    assert f.stat().st_mode & 0o077 == 0  # a session is a password
    f.write_text('# mine\n[tools]\nnode = "20"\n\n[env] # vars\nAOC_COOKIE = "old"\nX = "x"\n\n[tasks.a]\nrun = "b"\n')
    aoc.set_local("AOC_COOKIE", "new")
    aoc.set_local("AOC_EXTRACT", "no")
    assert tomllib.loads(f.read_text()) == {
        "tools": {"node": "20"},
        "env": {"AOC_COOKIE": "new", "AOC_EXTRACT": "no", "X": "x"},
        "tasks": {"a": {"run": "b"}},
    }
    assert f.read_text().startswith("# mine\n")
    f.write_text('env = { X = "x" }\n')  # a form it does not edit stays as it is
    with pytest.raises(aoc.Problem):
        aoc.set_local("AOC_COOKIE", "new")
    assert f.read_text() == 'env = { X = "x" }\n'


def test_setup_installs_git_crypt(repo, monkeypatch):
    path = repo / "path"
    put(repo, "path/mise", """#!/bin/sh
echo "$* | $MISE_CEILING_PATHS | $(/bin/ls -A "$MISE_CONFIG_DIR")" >> calls
[ ! -e works ] || { echo "#!/bin/sh" > path/git-crypt; /bin/chmod +x path/git-crypt; }
""").chmod(0o755)
    monkeypatch.setenv("PATH", str(path))
    monkeypatch.setitem(aoc.ENV, "PATH", str(path))
    monkeypatch.setattr(aoc, "unlocked", lambda: False)
    monkeypatch.setattr(aoc.getpass, "getpass", lambda prompt: "")

    def setup(yes: bool) -> str:
        out = io.StringIO()
        ui = aoc.UI(Console(file=out, highlight=False))
        monkeypatch.setattr(ui, "ask", lambda *args: yes)
        aoc.setup_data(ui)
        return " ".join(out.getvalue().split())

    assert "· git-crypt skipped" in setup(False) and not (repo / "calls").exists()
    assert "! git-crypt missing" in setup(True)  # mise could not install it
    put(repo, "works")
    assert "✓ git-crypt installed ? puzzle data locked" in setup(True)
    # mise sees this repo's config only: no parent directory's, no global one.
    assert set((repo / "calls").read_text().splitlines()) == {f"bootstrap packages apply --yes | {repo.parent} | "}
    assert "git-crypt installed" not in setup(True)  # there already


def test_setup(repo, monkeypatch):
    put(repo, "path/git-crypt", """#!/bin/sh
[ "$1" = lock ] && exec rm unlocked
key=$(cat "$2")
[ "$key" = nope ] || touch unlocked  # like git-crypt, also for another repo's key
[ "$key" = key ] || { echo bad key >&2; exit 1; }
""").chmod(0o755)
    monkeypatch.setenv("PATH", f"{repo / 'path'}:{os.environ['PATH']}")
    monkeypatch.setattr(aoc, "unlocked", lambda: (repo / "unlocked").exists())
    monkeypatch.delenv("AOC_COOKIE", raising=False)

    def http(path, form=None, cookie=None):
        if cookie == "good":
            return b'<a href="/2026/auth/logout">[Log Out]</a><div class="user">Santa <span>1*</span></div>'
        cookie and cookie.encode("latin-1")  # as urllib does
        if cookie == "00":
            raise aoc.Problem("HTTP 500")
        return b'<a href="/2026/auth/login">[Log In]</a>'

    monkeypatch.setattr(aoc, "http", http)

    def setup(pasted: list[str], yes: bool) -> tuple[bool, str, dict]:
        out = io.StringIO()
        ui = aoc.UI(Console(file=out, highlight=False, width=200))
        monkeypatch.setattr(ui, "ask", lambda *args: yes)
        monkeypatch.setattr(aoc.getpass, "getpass", lambda prompt: pasted.pop(0))
        aoc.setup(ui)
        assert not pasted
        return ui.bad, " ".join(out.getvalue().split()), tomllib.loads((repo / "mise.local.toml").read_text())["env"]

    b64 = lambda key: aoc.base64.b64encode(key).decode()
    bad, text, env = setup([b64(b"nope"), "session=00"], False)
    assert bad and "! puzzle data still locked bad key" in text and "! AoC session rejected" in text
    assert env == {"AOC_EXTRACT": "no"}
    bad, text, env = setup([b64(b"another repo's"), ""], False)
    assert bad and "! puzzle data still locked" in text and not aoc.unlocked()
    bad, text, env = setup(["", "expired"], False)
    assert bad and "· puzzle data skipped" in text and "! AoC session rejected" in text
    bad, text, env = setup(["", "53616c…"], False)  # shortened by the browser
    assert bad and "! AoC session rejected" in text
    bad, text, env = setup([b64(b"key"), "session=good\n"], True)
    assert not bad and "✓ puzzle data unlocked" in text and "✓ AoC session logged in as Santa" in text
    assert env == {"AOC_EXTRACT": "yes", "AOC_COOKIE": "good"}
    monkeypatch.setenv("AOC_COOKIE", "good")
    assert not setup([], True)[0]  # what is done is only checked
    monkeypatch.setenv("AOC_COOKIE", "00")
    bad, text, _ = setup(["good"], True)
    assert not bad and "· AoC session expired" in text and "✓ AoC session logged in as Santa" in text


def test_ruled_out():
    c = ["# wrong 1200 too high", "# wrong 800 too low", "# wrong abc"]
    assert aoc.ruled_out("1300", c) == [("1200", "v"), ("was too high", "w")]
    assert aoc.ruled_out("1200", c) == [("1200", "v"), ("was too high", "w")]
    assert aoc.ruled_out("700", c) == [("800", "v"), ("was too low", "w")]
    assert aoc.ruled_out("abc", c) == [("abc", "v"), ("was wrong", "w")]
    assert aoc.ruled_out("1000", c) is None


REPLIES = {
    "That's the right answer! You are one gold star closer to restoring snow operations.": ("correct", None),
    "That's not the right answer; your answer is too high. If you're stuck, make sure you're using "
    "the full input data. Please wait one minute before trying again. [Return to Day 7]": ("too high", "1 minute"),
    "That's not the right answer. Because you have guessed incorrectly 4 times on this puzzle, "
    "please wait 5 minutes before trying again.": ("wrong", "5 minutes"),
    "You gave an answer too recently; you have to wait after submitting an answer before trying "
    "again. You have 34s left to wait. [Return to Day 7]": ("too soon", "34s"),
    "You gave an answer too recently. You have 1m 4s left to wait.": ("too soon", "1m 4s"),
    "You don't seem to be solving the right level. Did you already complete it?": ("wrong level", None),
}


def test_replies():
    for text, want in REPLIES.items():
        assert aoc.parse_reply(f"<main>\n<article><p>{text}</p></article>\n</main>") == want


def test_calendar():
    assert aoc.unlocks(2026, 7) == datetime(2026, 12, 7, 5, tzinfo=timezone.utc)
    assert (aoc.last_day(2024), aoc.last_day(2025)) == (25, 12)
    assert aoc.Part(2025, 11, "a").next() == aoc.Part(2025, 11, "b")
    assert aoc.Part(2025, 11, "b").next() == aoc.Part(2025, 12, "a")
    assert aoc.Part(2025, 12, "a").next() is None


def test_current(repo):
    assert aoc.current(2026) == (aoc.Part(2026, 1, "a"), "nothing in 2026 yet")
    put(repo, "2026/day05/input.txt")
    assert aoc.current(2026) == (aoc.Part(2026, 5, "a"), "latest day")
    put(repo, "2026/day05/a.ans", "input 1\n")
    assert aoc.current(2026) == (aoc.Part(2026, 5, "b"), "5a solved")
    put(repo, "2026/day05/b.ans", "input 2\n")
    assert aoc.current(2026) == (aoc.Part(2026, 6, "a"), "5b solved")
    put(repo, "2026/day12/a.ans", "input 3\n")
    assert aoc.current(2026) == (aoc.Part(2026, 12, "a"), "2026 complete")


def test_judge():
    R, p = aoc.Result, aoc.Part(2024, 1, "a")
    assert aoc.judge("42", R(0, "42", 1, ""), p) == ("✓", "42", [])
    assert aoc.judge("42", R(0, "", 0, "42"), p)[0] == "✓"  # legacy: the last stderr line
    assert aoc.judge("42", R(0, "41", 1, ""), p) == ("✗", "41", [("want", "w"), ("42", "v")])
    assert aoc.judge("42", R(0, "", 0, ""), p)[1] == "no output"
    assert aoc.judge("42", R(1, "", 0, "boom"), p)[:2] == ("!", "exit 1")
    assert aoc.judge(None, R(0, "7", 1, ""), p)[:2] == ("?", "7")


def test_problem_note_renders(tmp_path):
    with pytest.raises(aoc.Problem) as e:
        aoc.sh("ls", "no-such-file", cwd=tmp_path)
    assert aoc.styled(e.value.note).plain  # install() fails through sh(), whose note renders


def test_exit_code():
    ui = aoc.UI(Console(file=io.StringIO()))
    with ui.action("get 2026/7"):
        raise aoc.Problem("no cookie")
    assert ui.bad and ui.summary() == 1


def test_questions_fit_one_line(monkeypatch):
    monkeypatch.setattr(aoc, "getchar", lambda: "\r")
    for what, *keys in (("submit 123456789012345", "to submit"), ("examples", "to let Claude extract them", "to do it by hand")):
        out = io.StringIO()
        assert aoc.UI(Console(file=out, force_terminal=True, color_system=None, width=80)).ask(what, *keys)
        question = out.getvalue().split("\r")[0]  # what follows clears this one line
        assert "\n" not in question and len(question) < 80


def test_piped_output_is_plain():
    out = io.StringIO()
    ui = aoc.UI(Console(file=out, highlight=False, width=40))
    assert not ui.live
    ui.group("2026/7a.py", "edited last")
    with ui.action("run example2 blinks=6", timed=True) as a:
        a.line("step 1")
        a.end("✗", "21", [("want", "w"), ("22", "v")], keep=True)
    ui.tally("✗", "2026/7a.py example2 blinks=6", "21", "22")
    assert ui.summary() == 1
    text = out.getvalue()
    assert "\x1b" not in text
    lines = text.splitlines()
    assert lines[0] == "2026/7a.py  edited last"
    assert lines[1] == "      ┌ step 1"
    assert lines[2].startswith("  ✗ run example2 blinks=6    21") and "want 22" in lines[2]  # not wrapped at 40
    assert lines[4].startswith("1 failed")
    assert lines[5:] == ["failed:", "  - 2026/7a.py example2 blinks=6  21, want 22"]


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
