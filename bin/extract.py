"""Turn a day's puzzle.html into example inputs and .ans lines; used by `aoc extract`.

Claude only picks which code blocks are examples, their parameters and the answers the
text states for them. This module copies the blocks verbatim and writes every file.
"""

import html
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

SYSTEM = """You turn Advent of Code puzzle pages into test cases. A part's solution is a
function: puzzle input → answer, with every rule of that part built in. A correct
solution must pass every test case, so take only what the text states."""

TASK = """Extract test cases for part {parts}. A test case is an example input, its
parameter values and the answer the text states for it.{known}

<definitions>
question: what the part asks about the real input.
example: an input the text gives, in the real input's format, read unchanged by the
  function. Part 2 may reuse part 1's examples or add its own. Text the rules produce
  from an input, such as an unfolded or widened copy, is not an example.
parameter: a value the function needs besides the input that is not the same for
  every example and the real input of the part, and that the input does not
  determine. Name it with the text's word, else a terse descriptive name.
answer: the example's result to the question, as the text states it.
</definitions>

<examples>
<example>Examples exit a maze at speed 1 and 3, the real input at speed 5 → parameter
  speed, real value 5.</example>
<example>Example robots move on an 11×7 grid, real ones on 101×103, positions spanning
  the grid → no parameter, the input implies it.</example>
<example>Cheats last 2 steps in part 1 and 20 in part 2 → a rule, no parameter.</example>
<example>A block wraps one long line over several lines for display → not an
  example.</example>
<example>Asks how many paths are at least 100 long; the text lists how many are exactly
  4, 6, 8 long → no answer.</example>
<example>Asks which byte first blocks the exit → the byte is the answer, not a
  parameter.</example>
</examples>

Work through these steps before you answer, for each part:
1. Copy the question.
2. List the parameters with their real values.
3. For each answer the text states, quote its sentence, then give the example (its
   block number, or inline text copied exactly), its parameter values and the answer.
4. Check each test case: the quote states this answer to the question, the example is
   a complete input, and every parameter varies. Fix or drop the ones that fail."""

# Field order is the order the model writes in: question and parameters first, and
# each run's quote before its answer.
RUN = {
    "type": "object",
    "properties": {
        "quote": {"type": "string"},
        "block": {"type": "integer"},
        "inline": {"type": "string"},
        "parameters": {"type": "object", "additionalProperties": {"type": "string"}},
        "answer": {"type": "string"},
    },
    "required": ["quote", "parameters", "answer"],
}
PARAM = {
    "type": "object",
    "properties": {"name": {"type": "string"}, "real": {"type": "string"}},
    "required": ["name", "real"],
}
SCHEMA = {
    "type": "object",
    "properties": {
        "parts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "part": {"enum": ["a", "b"]},
                    "question": {"type": "string"},
                    "parameters": {"type": "array", "items": PARAM},
                    "runs": {"type": "array", "items": RUN},
                },
                "required": ["part", "question", "parameters", "runs"],
            },
        }
    },
    "required": ["parts"],
}

# 2022/03 closes a block as </pre></code>, so accept both orders.
PRE = re.compile(r"<pre><code>(.*?)</(?:code></pre|pre></code)>", re.S)
# AoC leaves < and > in code blocks unescaped (2023/19: `a<2006:qkq,m>2090`), so strip
# only the tags it uses for highlighting, never anything between angle brackets.
TAG = re.compile(r"</?(?:em|span|a|b|i|sup|sub|code)(?:\s[^<>]*)?>")


class Failed(Exception):
    """Claude gave no result; the text says why."""


def reason(out: subprocess.CompletedProcess) -> str:
    """Why a call failed: the message in Claude's JSON, else the last line it printed."""
    try:
        return str(json.loads(out.stdout)["result"])
    except (ValueError, KeyError, TypeError):
        lines = (out.stderr.strip() or out.stdout.strip()).splitlines()
        return lines[-1] if lines else f"claude: exit {out.returncode}"


def lists_examples(ans: Path) -> bool:
    """An example line or `# no examples`; `# wrong` and other comments don't count."""
    for line in ans.read_text().splitlines() if ans.exists() else []:
        words = line.split()
        if line.strip().startswith("# no examples") or words and words[0][0] != "#" and words[0] != "input":
            return True
    return False


def key(name: str) -> str:
    return re.sub(r"\W", "_", name.strip().lower())


def extract(day: Path, parts: str, model: str = "opus") -> float | None:
    """Write examples and .ans lines for the parts shown in puzzle.html ("ab", or "a" on
    the last day) whose .ans has none. Returns what Claude cost, None if nothing to do."""
    page = (day / "puzzle.html").read_text()
    shown = parts[: page.count('<article class="day-desc">')]
    todo = [p for p in shown if not lists_examples(day / f"{p}.ans")]
    if not todo:
        return None
    if os.environ.get("AOC_EXTRACT") == "no":
        raise Failed("off, see aoc setup")

    blocks = [html.unescape(TAG.sub("", b)) for b in PRE.findall(page)]
    counter = iter(range(1, len(blocks) + 1))
    numbered = PRE.sub(lambda m: f"<p>[block {next(counter)}]</p>{m.group(0)}", page)

    # Part b is usually extracted after a; reuse a's parameter names.
    known = ""
    if "a" not in todo and (day / "a.ans").exists():
        names = sorted({kv.split("=")[0] for kv in (day / "a.ans").read_text().split() if "=" in kv})
        if names:
            known = f"\nPart 1 uses the parameters: {', '.join(names)}."
    label = " and ".join(f"{'1' if p == 'a' else '2'} ({p})" for p in todo)
    prompt = f"<puzzle>\n{numbered}\n</puzzle>\n\n" + TASK.format(parts=label, known=known)

    # A neutral cwd and no setting sources keep CLAUDE.md, memory and hooks out.
    try:
        out = subprocess.run(
            ["claude", "-p", "--model", model, "--effort", "xhigh", "--tools", "",
             "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config",
             "--system-prompt", SYSTEM, "--output-format", "json", "--json-schema", json.dumps(SCHEMA)],
            input=prompt, capture_output=True, text=True, cwd=tempfile.gettempdir(),
        )
    except FileNotFoundError:
        raise Failed("claude not found") from None
    if out.returncode:
        raise Failed(reason(out))
    try:
        result = json.loads(out.stdout)
        found = result["structured_output"]["parts"]
    except (ValueError, KeyError, TypeError):
        raise Failed("no result from claude") from None

    # Reuse an existing input with the same text; otherwise the next free exampleN name.
    known_inputs = {f.read_text().rstrip("\n"): f.stem for f in day.glob("*.txt") if f.stem != "input"}

    def name_for(text: str) -> str:
        k = text.rstrip("\n")
        if k not in known_inputs:
            n = 1
            while (day / f"example{n if n > 1 else ''}.txt").exists():
                n += 1
            known_inputs[k] = f"example{n if n > 1 else ''}"
            (day / f"{known_inputs[k]}.txt").write_text(k + "\n")
        return known_inputs[k]

    for part in found:
        p = part["part"]
        if p not in todo:
            continue
        todo.remove(p)
        real = {key(x["name"]): x["real"].strip() for x in part["parameters"]}

        runs = []
        for run in part["runs"]:
            block = run.get("block")
            text = blocks[block - 1] if isinstance(block, int) and 0 < block <= len(blocks) else run.get("inline", "")
            answer = run["answer"].strip()
            if not text.strip() or not answer or re.search(r"\s", answer):
                continue
            values = {key(k): str(v).strip() for k, v in run["parameters"].items()}
            runs.append((name_for(text), values, answer))

        # A parameter varies across the runs and the input; drop the others.
        vary = [k for k in real if len({real[k]} | {v.get(k, real[k]) for _, v, _ in runs}) > 1]

        def params(values: dict) -> str:
            return " ".join(f"{k}={values.get(k, real[k])}" for k in vary)

        ans = day / f"{p}.ans"
        old = ans.read_text().splitlines() if ans.exists() else []
        # Every run lists all parameters, the input line too: the real values. get adds
        # the accepted answer to it once the part is solved.
        added = [" ".join(x for x in (n, params(v), a) if x) for n, v, a in runs] or ["# no examples"]
        if vary:
            inputs = [l for l in old if l.split()[:1] == ["input"]]
            accepted = [f for f in inputs[0].split()[1:] if "=" not in f][-1:] if inputs else []
            old = [l for l in old if l not in inputs]
            added.insert(0, "  ".join(["input", params({}), *accepted]))
        ans.write_text("\n".join(old + added) + "\n")

    for p in todo:  # parts the model left out
        with (day / f"{p}.ans").open("a") as f:
            f.write("# no examples\n")
    return result.get("total_cost_usd", 0.0)
