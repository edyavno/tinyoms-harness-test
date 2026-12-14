# TinyOMS harness test

When is a minimal coding-agent harness enough? This repo is a small, reproducible experiment that compares [Freehand](https://github.com/microsoft/FreeHand) (a minimal harness) with the vendors' own harnesses (Claude Code, Codex CLI) and OpenCode, on the same models, the same bugs and the same scoring.

The code under test is [TinyOMS](https://github.com/edyavno/tinyoms), a small, single threaded, in-memory order management system in Java. This repo adds six seeded bugs, hidden tests, the runner and scoring scripts, and the results. The TinyOMS commit used is pinned in [`TINYOMS_COMMIT`](TINYOMS_COMMIT).

## What was tested

- **Models**, all through OpenRouter with the provider pinned (no fallbacks): Claude Sonnet 5.5 and Claude Opus 5.5 (served by Anthropic), GPT-6.3 Astra (served by OpenAI).
- **Harnesses:** Freehand 0.1.3, OpenCode 1.19.6, and the model vendor's own harness: Claude Code 2.1.337 for the Claude models, Codex CLI 0.177.4 for GPT-6.3 Astra.
- **Effort:** medium for every harness and model.
- **Task:** six seeded bugs ([`bugs/`](bugs/)), each given to the agent as a vague ops-style report ([`reports/`](reports/)). Two runs per bug per harness, so 12 runs per harness per model, **108 runs** in total.
- **Pass** means the fix passes the bug's hidden test, the original public tests, and the other five hidden tests. The agent never sees the hidden tests, and its own test edits don't count toward scoring.

## Results

| Model | Harness | Passed | Mean cost/run | Mean input tokens | Median time | Wrote a test |
|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | Claude Code | 12/12 | $0.0509 | 102,834 | 12.8 s | 0/12 |
| Claude Sonnet 5.5 | Freehand | 11/12 | $0.0382 | 44,801 | 16.8 s | 0/12 |
| Claude Sonnet 5.5 | OpenCode | 12/12 | $0.0427 | 74,245 | 17.3 s | 1/12 |
| Claude Opus 5.5 | Claude Code | 12/12 | $0.2117 | 212,082 | 36.0 s | 12/12 |
| Claude Opus 5.5 | Freehand | 12/12 | $0.1878 | 128,594 | 44.5 s | 12/12 |
| Claude Opus 5.5 | OpenCode | 12/12 | $0.2457 | 248,705 | 43.1 s | 12/12 |
| GPT-6.3 Astra | Codex CLI | 12/12 | $0.2972 | 144,933 | 29.3 s | 12/12 |
| GPT-6.3 Astra | Freehand | 12/12 | $0.1903 | 71,611 | 30.0 s | 12/12 |
| GPT-6.3 Astra | OpenCode | 12/12 | $0.2611 | 121,268 | 28.3 s | 12/12 |

Total billed cost for the 108 runs: $18.31. Costs are OpenRouter's billed figure per generation.

- Freehand was the cheapest harness on every model, and it used the fewest input tokens (about half of Codex's on GPT-6.3 Astra, under half of Claude Code's on Sonnet).
- The one miss was Freehand on Sonnet, bug B1, run 2: it fixed the bug but also changed what happens when a fill completes an order during a pending replace, which failed B1's and A1's hidden tests.
- Compare harnesses within a model, not across models. "Medium" effort isn't calibrated the same way across vendors.

Per-run data: [`results/sonnet-5.5.csv`](results/sonnet-5.5.csv), [`results/opus-5.5.csv`](results/opus-5.5.csv), [`results/gpt-6.3-astra.csv`](results/gpt-6.3-astra.csv), and the summary in [`results/summary.csv`](results/summary.csv). Every agent's diff is in [`results/diffs/`](results/diffs/). The full lab notes, including setup changes, extra runs that were excluded from the comparison (Freehand at its default high effort, OpenCode without its plugin pre-installed, an earlier round with more pointed bug reports), and caveats, are in [`results/results.md`](results/results.md).

## Limits

- Small samples: 12 runs per cell. No difference here is statistically significant.
- The bugs are single-line defects in a ~1,400-line codebase, and the stronger models fixed all of them. Harder, multi-file bugs would be needed to separate the harnesses on quality.
- Each harness talks to the model through a different API (Anthropic Messages for Claude Code, Responses for Codex, Chat Completions for Freehand, OpenRouter's SDK provider for OpenCode).
- OpenCode was run with its `@opencode-ai/plugin` package pre-installed in its config folder. Without that, each run in a fresh home spent 1 to 8 minutes installing it at startup (see the lab notes).

## Layout

```
bugs/           six bug patches (B1 B2 B3 A1 A2 A5) and what each one breaks
hidden-tests/   the hidden JUnit tests, one per bug
reports/        the vague bug reports the agents got (task-<bug>.txt; common.md and <bug>.md are the parts)
scripts/        setup, bug check, workspace prep, sandboxed runner, OpenRouter relay, scoring, collection
results/        per-run CSVs, summary, agent diffs, lab notes
TINYOMS_COMMIT  the TinyOMS commit the bugs apply to
```

## Rerunning it

You need Linux with [bubblewrap](https://github.com/containers/bubblewrap), git, Python 3, curl, Node.js and npm, and your own [OpenRouter](https://openrouter.ai) API key. The runs cost real money. The 108 runs above cost $18.31.

1. Build a toolchain folder and point `HARNESS_ENV` at it. It's bound read-only at `/opt/harness` inside the sandbox and needs:
   - `jdk/`: JDK 21 (used: Temurin 21.0.13.1+2)
   - `maven/`: Maven (used: 3.8.7)
   - `fh-venv/`: a Python venv with Freehand 0.1.3 installed from commit `67dfee3` of microsoft/FreeHand (used: Python 3.13.5)
   - `claude/`: `npm install @anthropic-ai/claude-code@2.1.337`
   - `opencode/`: `npm install opencode-ai@1.19.6`
   - `codex/`: `npm install @openai/codex@0.177.4`
2. Put `$HARNESS_ENV/jdk/bin` and `$HARNESS_ENV/maven/bin` on your `PATH`, then run `scripts/setup.sh`. It clones TinyOMS into `.work/`, checks the pinned commit, warms your Maven cache (the agents build offline from a copy of it), and installs the OpenCode plugin template with `npm ci`.
3. Check the bugs: `scripts/check-bugs.sh`.
4. Run a model. The key is read from the environment only. Never commit it.

   ```bash
   export OPENROUTER_API_KEY=...        # your own key
   scripts/drive.sh anthropic/claude-sonnet-5.5 anthropic 5
   scripts/drive.sh anthropic/claude-opus-5.5 anthropic 14
   scripts/drive.sh openai/gpt-6.3-astra openai 20
   python3 scripts/collect.py runs/gpt-6.3-astra results-astra.csv
   ```

   The last argument to `drive.sh` is a spend cap in USD. One run is `python3 scripts/run.py <cc|cx|fhm|oc3> <model> <provider> <bug> <rep>`.

Notes:
- If your key has a spending limit, keep a few dollars of headroom. OpenRouter holds the request's full `max_tokens` cost against the key's limit before each request (about $2.60 for GPT-6.3 Astra), so a nearly used-up key fails with HTTP 402.
- The scripts here are the ones used for the runs, merged into one runner and with machine-specific paths made relative. The merged runner itself was not used for the published runs; the bug check and the scoring script were re-checked against the pinned commit.
- Toolchain for the earliest Sonnet runs (Dec 8, 2026): the JDK and Maven came from the OS packages (OpenJDK 21, exact build not recorded). All later runs used the versions listed above.

## License

Apache-2.0. See [LICENSE](LICENSE).
