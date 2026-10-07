"""Turn a day's puzzle.html into example inputs and .ans lines; run by the extract task.

Claude only picks which code blocks are examples and what answers the text states for
them. This script copies the blocks verbatim and writes every file.
Usage: extract.py DAY_DIR PARTS   (PARTS: "ab", or "a" on the last day)
"""

import html
import json
import re
import subprocess
import sys
from pathlib import Path

PROMPT = """This is an Advent of Code puzzle page. Its code blocks are numbered [block N].
List the example puzzle inputs for part(s) {parts} and every expected answer the text states for them.

- An example is a complete puzzle input in the same format as the real input. Ignore blocks that show intermediate states, explanations or outputs.
- Part 2 often shows a transformed version of an example (expanded, tiled, unfolded, widened, or annotated with markers). That is not an input: give part 2's answer on the original example's block.
- The page sometimes wraps one long input line over several lines for display. Such a block is not a valid input; leave it out.
- Refer to an example in a code block by its number. For an example given inline in the text, copy it into "inline" exactly.
- One run per stated answer: part ("a" = part 1, "b" = part 2) and the answer exactly as it would be submitted.
- Only answers the text states for the same question the real puzzle asks. Never compute, count or sum an answer yourself; a number for a different question (e.g. "exactly" where the puzzle asks "at least") is not an answer.
- settings: only values the example uses that differ from the real puzzle and that the input itself does not contain, such as a grid size or a number of steps. Never a rule of the puzzle itself, and never a value the real puzzle uses too. Usually empty.
- Name a setting after the word the puzzle text itself uses for that quantity ("after 6 blinks" → blinks, "the row where y=10" → row, "11 tiles wide" → width), lowercase snake_case, so a reader of the story recognises it. If the text has no word for it, choose a terse, descriptive, intuitive name whose value reads unambiguously ("coordinates range from 0 to 6" → max_coordinate=6, not size). Use the same name in both parts.
- If the text states answers for several settings (for example after 1, 2 and 6 steps), add one run per stated answer.
- Leave out examples whose answer the text does not state."""

SCHEMA = {
    "type": "object",
    "properties": {
        "examples": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "block": {"type": "integer"},
                    "inline": {"type": "string"},
                    "runs": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "part": {"enum": ["a", "b"]},
                                "answer": {"type": "string"},
                                "settings": {"type": "object", "additionalProperties": {"type": "string"}},
                            },
                            "required": ["part", "answer"],
                        },
                    },
                },
                "required": ["runs"],
            },
        }
    },
    "required": ["examples"],
}

# 2022/03 closes a block as </pre></code>, so accept both orders.
PRE = re.compile(r"<pre><code>(.*?)</(?:code></pre|pre></code)>", re.S)
# AoC leaves < and > in code blocks unescaped (2023/19: `a<2006:qkq,m>2090`), so strip
# only the tags it uses for highlighting, never anything between angle brackets.
TAG = re.compile(r"</?(?:em|span|a|b|i|sup|sub|code)(?:\s[^<>]*)?>")


def lists_examples(ans: Path) -> bool:
    """Any line but `input`, including `# no examples`."""
    return ans.exists() and any(
        line.split() and line.split()[0] != "input" for line in ans.read_text().splitlines()
    )


def main() -> None:
    day, parts = Path(sys.argv[1]), sys.argv[2]
    page = (day / "puzzle.html").read_text()
    shown = parts[: page.count('<article class="day-desc">')]
    todo = [p for p in shown if not lists_examples(day / f"{p}.ans")]
    if not todo:
        return

    blocks = [html.unescape(TAG.sub("", b)) for b in PRE.findall(page)]
    counter = iter(range(1, len(blocks) + 1))
    numbered = PRE.sub(lambda m: f"<p>[block {next(counter)}]</p>{m.group(0)}", page)

    print(f"  asking claude for part {' and '.join(todo)} examples…", flush=True)
    out = subprocess.run(
        ["claude", "-p", "--model", "sonnet", "--tools", "", "--no-session-persistence",
         "--output-format", "json", "--json-schema", json.dumps(SCHEMA),
         PROMPT.format(parts=" and ".join(todo))],
        input=numbered, capture_output=True, text=True, check=True,
    )
    examples = json.loads(out.stdout)["structured_output"]["examples"]

    # Reuse an existing input with the same text; otherwise the next free exampleN name.
    known = {f.read_text().rstrip("\n"): f.stem for f in day.glob("*.txt") if f.stem != "input"}

    def name_for(text: str) -> str:
        key = text.rstrip("\n")
        if key not in known:
            n = 1
            while (day / f"example{n if n > 1 else ''}.txt").exists():
                n += 1
            known[key] = f"example{n if n > 1 else ''}"
            (day / f"{known[key]}.txt").write_text(key + "\n")
            print(f"+ {known[key]}.txt")
        return known[key]

    lines: dict[str, list[str]] = {p: [] for p in todo}
    for ex in examples:
        block = ex.get("block")
        text = blocks[block - 1] if isinstance(block, int) and 0 < block <= len(blocks) else ex.get("inline", "")
        runs = [r for r in ex["runs"] if r["part"] in todo and r["answer"].strip() and not re.search(r"\s", r["answer"].strip())]
        if not text.strip() or not runs:
            continue
        name = name_for(text)
        for r in runs:
            settings = " ".join(
                re.sub(r"\W", "_", k.lower()) + "=" + str(v).strip()
                for k, v in sorted((r.get("settings") or {}).items())
            )
            lines[r["part"]].append(" ".join(x for x in (name, settings, r["answer"].strip()) if x))

    for p in todo:
        with (day / f"{p}.ans").open("a") as f:
            for line in lines[p] or ["# no examples"]:
                f.write(line + "\n")
                print(f"+ {p}.ans {line}")


if __name__ == "__main__":
    main()
