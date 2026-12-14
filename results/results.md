> **Lab notes, as written during the runs.** Paths refer to the original working folder. Raw run folders (`runs/`, `round2/runs/`, `round3-opus/runs/`, `round4-astra/runs/`: transcripts, relay logs, scores) are not published. The per-run CSVs and agent diffs for the 108 compared runs are in this folder. Arm labels: `cc` Claude Code, `cx` Codex CLI, `fh` Freehand at default (high) effort, `fhm` Freehand at medium effort, `oc`/`oc2` OpenCode batches 1 and 2, `oc3` OpenCode with its plugin pre-installed. The comparison uses `cc`/`cx`, `fhm` and `oc3`.

# TinyOMS Phase 2: harness comparison (Sonnet 5.5 via OpenRouter, pinned to Anthropic)

**Combined spend: $4.0737** = round 1 $0.6624 (12 runs) + round 2 $1.7632 (30 Claude Code/Freehand runs) + OpenCode batch 1 $0.5378 (12 runs) + OpenCode batch 2 (rerun) $0.5974 (12 runs) + OpenCode oc3 experiment $0.5129 (12 runs, outside the comparison), billed per OpenRouter generation. The OpenRouter key shows $4.07 used of its $18 limit ($13.93 left), including ~$0.0003 of connectivity tests.

**Scope:** Claude Code (effort medium), Freehand (effort high and medium) and OpenCode (variant medium; run twice, as batch 1 and an identical rerun, batch 2), all on Claude Sonnet 5.5 via OpenRouter pinned to Anthropic, in the same bubblewrap sandbox and relay. z3e8's pyharness was planned but skipped because it can't select Sonnet 5.5 without a source change (see Caveats). Grok Build arm was run but excluded from the comparison (different setup: no test tooling on its VMs, plan-billed not metered); raw data kept in grok-build-arm.md and round2/arm-runs/. The OpenCode "plugin pre-installed" batch (oc3) is a separate experiment with a changed setup, so it has its own section below and is not in the comparison tables.

## Combined view (both rounds)
| Harness | Runs | Hidden pass | Total $ | Mean $/run | Mean wall s | Mean input tok (cached share) | Mean output tok | Mean requests | Mean tool calls | Added a test |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Code 2.1.337 (effort medium, default) | 18 | 18/18 | 0.8815 | 0.0490 | 12.8 | 98,051 (87%) | 965 | 4.7 | 3.7 | 0/18 |
| Freehand 0.1.3 (effort high, default) | 18 | 17/18 | 1.3505 | 0.0750 | 30.3 | 86,240 (80%) | 2,563 | 7.6 | 7.4 | 18/18 |
| Freehand 0.1.3 (effort medium, set) | 6 | 6/6 | 0.1936 | 0.0323 | 13.7 | 29,662 (73%) | 1,021 | 5.7 | 4.7 | 0/6 |
| OpenCode 1.19.6 (`--variant medium`), batch 1 | 12 | 12/12 | 0.5378 | 0.0448 | 157.1 | 74,508 (85%) | 1,063 | 4.9 | 3.9 | 0/12 |
| OpenCode 1.19.6 (`--variant medium`), batch 2 (rerun) | 12 | 12/12 | 0.5974 | 0.0498 | 168.3 | 83,246 (85%) | 1,194 | 5.2 | 4.2 | 1/12 |
| OpenCode 1.19.6 (`--variant medium`), both batches | 24 | 24/24 | 1.1352 | 0.0473 | 162.7 | 78,877 (85%) | 1,128 | 5.1 | 4.1 | 1/24 |

Round 1 used pointed bug reports (repro steps plus expected vs. actual) on B1–B3. Round 2 used vague ops-style reports on B1–B3 plus three new state-machine bugs, A1, A2 and A5. Freehand at medium effort (1 rep per bug) and OpenCode (2 reps per bug, two batches) ran in round 2 only.

## Round 2 (harder round), Dec 8, 2026: 00:16–00:53 ET (Claude Code and Freehand), 10:05–10:57 ET (OpenCode batch 1), 12:20–13:03 ET (OpenCode batch 2)
**What changed**
- The reports are vague, written as an ops user would describe the symptom: no component names, no repro and no protocol terms (`round2/prompts/`). The prompt header adds "the existing tests all pass, so they may not cover this."
- There are 3 new bugs from the alternates list, each with a patch, a hidden test and a check-bugs verification, kept only on the box in `round2/harness/` (not in either repo):
  - **A1:** a fill during a pending cancel or replace doesn't reduce leaves (`if (!pending)` gate), so an order fully traded during a cancel ends up partly done.
  - **A2:** after a fill during a pending replace, a venue reject restores the pre-fill state (`previousState` isn't updated).
  - **A5:** a fill delivered before its ack (`STEP R`) is dropped, because the `New + FILL` transition row is missing.
  - `round2/harness/check-bugs-r2.sh`: on the clean tree, public and all 6 hidden tests pass. Each patch keeps the public tests green and fails its own hidden test. A1 and A5 also trip B1's hidden test, which was acceptable because all hidden tests are secret.
  - Two other candidates (A10, "replace ack resets leaves", and A7, "price amend keeps priority") were dropped because the public tests already caught them (`round2/harness/rejected-candidates/`).
- **Effort control:** the main grid ran each harness at its defaults (Claude Code medium, Freehand high), 2 reps. I also ran Freehand at `--effort medium` (matched to Claude Code), 1 rep per bug. All 6 of those requests were confirmed to send `reasoning.effort=medium`.
- Same sandbox, $1.50 per-run limit, 20-minute timeout and between-run spend check as round 1. No run hit a limit.
- **OpenCode arm (added later, same setup):** opencode-ai 1.19.6 (npm, pinned under `/opt/harness/opencode`), run as `opencode run --pure --auto --format json --variant medium -m openrouter/anthropic/claude-sonnet-5.5`. It goes through the same relay via `provider.openrouter.options.baseURL` in `opencode.json`. All 59 Sonnet requests in batch 1 and all 63 in batch 2 carried `reasoning.effort=medium`, and every billed generation was served by Anthropic.
- **OpenCode rerun (batch 2):** the same 12 runs again with nothing changed (same version, command, flags, relay, sandbox, prompts, scoring), stored as `round2/runs/oc2-*` and as `oc2-*` rows in the CSVs. The only code change was a guard in `tools/run.py`/`tools/drive4.sh` that kills a run if total new spend would reach $2. It never fired. LSPs and formatters were off (its default here).

**Pass grid (✓ = hidden test passed, with cost per run)**
| Bug (round 2, vague report) | Claude Code | Freehand (high) | Freehand (medium) | OpenCode batch 1 | OpenCode batch 2 |
|---|---|---|---|---|---|
| B1 | ✓ $0.098 ✓ $0.062 | ✓ $0.107 ✓ $0.097 | ✓ $0.044 | ✓ $0.060 ✓ $0.055 | ✓ $0.124 ✓ $0.062 |
| B2 | ✓ $0.036 ✓ $0.037 | ✓ $0.062 ✓ $0.059 | ✓ $0.021 | ✓ $0.029 ✓ $0.026 | ✓ $0.026 ✓ $0.028 |
| B3 | ✓ $0.040 ✓ $0.041 | ✓ $0.050 ✓ $0.055 | ✓ $0.024 | ✓ $0.052 ✓ $0.054 | ✓ $0.030 ✓ $0.022 |
| A1 | ✓ $0.048 ✓ $0.058 | ✓ $0.088 ✗ $0.126 | ✓ $0.030 | ✓ $0.040 ✓ $0.041 | ✓ $0.068 ✓ $0.082 |
| A2 | ✓ $0.055 ✓ $0.039 | ✓ $0.099 ✓ $0.073 | ✓ $0.029 | ✓ $0.031 ✓ $0.065 | ✓ $0.036 ✓ $0.040 |
| A5 | ✓ $0.051 ✓ $0.046 | ✓ $0.058 ✓ $0.083 | ✓ $0.045 | ✓ $0.039 ✓ $0.045 | ✓ $0.042 ✓ $0.038 |

**Round 2 by harness**
| Harness | Runs | Hidden pass | Total $ | Mean $/run | Mean wall s | Mean input tok (cached share) | Mean output tok | Mean requests | Mean tool calls | Added a test |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Code 2.1.337 (effort medium, default) | 12 | 12/12 | 0.6111 | 0.0509 | 13.7 | 102,834 (88%) | 1,042 | 4.8 | 3.8 | 0/12 |
| Freehand 0.1.3 (effort high, default) | 12 | 11/12 | 0.9585 | 0.0799 | 32.2 | 94,963 (81%) | 2,699 | 7.8 | 7.6 | 12/12 |
| Freehand 0.1.3 (effort medium, set) | 6 | 6/6 | 0.1936 | 0.0323 | 13.7 | 29,662 (73%) | 1,021 | 5.7 | 4.7 | 0/6 |
| OpenCode 1.19.6 (`--variant medium`), batch 1 | 12 | 12/12 | 0.5378 | 0.0448 | 157.1 | 74,508 (85%) | 1,063 | 4.9 | 3.9 | 0/12 |
| OpenCode 1.19.6 (`--variant medium`), batch 2 (rerun) | 12 | 12/12 | 0.5974 | 0.0498 | 168.3 | 83,246 (85%) | 1,194 | 5.2 | 4.2 | 1/12 |
| OpenCode 1.19.6 (`--variant medium`), both batches | 24 | 24/24 | 1.1352 | 0.0473 | 162.7 | 78,877 (85%) | 1,128 | 5.1 | 4.1 | 1/24 |

**Round 2 per run**
| Run | Bug | Hidden | Public | Other hidden ok | Cost $ | In tok (cached) | Out tok | Wall s | Req | Tools | Main diff | Test added | Quality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cc-A1-r1 | A1 | pass | pass | 5/5 | 0.0478 | 85,883 (73,750) | 1,012 | 12.5 | 4 | 3 | +1 −3 | no | Fix right; adds a defensive `Math.max(…, 0)` clamp the original lacks |
| cc-A1-r2 | A1 | pass | pass | 5/5 | 0.0577 | 112,409 (98,127) | 1,220 | 15.0 | 5 | 4 | +1 −3 | no | Fix right; adds a defensive `Math.max(…, 0)` clamp the original lacks |
| cc-A2-r1 | A2 | pass | pass | 5/5 | 0.0547 | 147,139 (136,006) | 1,330 | 16.5 | 7 | 6 | +3 −1 | no | Clean: restores previousState = PartiallyFilled on a pending fill |
| cc-A2-r2 | A2 | pass | pass | 5/5 | 0.0390 | 98,143 (89,642) | 878 | 12.0 | 5 | 4 | +3 −1 | no | Clean: restores previousState = PartiallyFilled on a pending fill |
| cc-A5-r1 | A5 | pass | pass | 5/5 | 0.0510 | 91,051 (77,277) | 887 | 12.0 | 4 | 3 | +1 −0 | no | Clean: restored the New+FILL transition row |
| cc-A5-r2 | A5 | pass | pass | 5/5 | 0.0463 | 85,833 (73,824) | 885 | 12.5 | 4 | 3 | +1 −0 | no | Clean: restored the New+FILL transition row |
| cc-B1-r1 | B1 | pass | pass | 5/5 | 0.0982 | 118,997 (89,148) | 1,466 | 16.0 | 5 | 4 | +1 −1 | no | Clean: leaves against order.quantity (as original) |
| cc-B1-r2 | B1 | pass | pass | 5/5 | 0.0624 | 116,162 (101,602) | 1,586 | 17.0 | 5 | 4 | +1 −2 | no | Clean: leaves against order.quantity (as original) |
| cc-B2-r1 | B2 | pass | pass | 5/5 | 0.0359 | 80,773 (72,521) | 803 | 12.0 | 4 | 3 | +1 −1 | no | Clean: dropped terminal gate |
| cc-B2-r2 | B2 | pass | pass | 5/5 | 0.0369 | 97,282 (89,700) | 894 | 13.0 | 5 | 4 | +1 −1 | no | Clean: dropped terminal gate |
| cc-B3-r1 | B3 | pass | pass | 5/5 | 0.0404 | 100,715 (91,146) | 735 | 14.5 | 5 | 4 | +1 −1 | no | Clean: expire unless DAY |
| cc-B3-r2 | B3 | pass | pass | 5/5 | 0.0408 | 99,621 (90,127) | 802 | 11.5 | 5 | 4 | +1 −1 | no | Clean: expire unless DAY |
| fh-A1-r1 | A1 | pass | pass | 5/5 | 0.0884 | 93,757 (73,232) | 2,975 | 36.0 | 7 | 7 | +1 −3 | yes | Fix right; adds a defensive `Math.max(…, 0)` clamp the original lacks |
| fh-A1-r2 | A1 | **FAIL** | pass | 4/5 | 0.1260 | 189,256 (165,461) | 5,000 | 60.7 | 12 | 11 | +5 −3 | yes | FAIL: fixed leaves, but also kept a fully filled order Pending (previousState=Filled) instead of Filled, so the late reject is not LATE; contradicts README; also broke B1 hidden |
| fh-A2-r1 | A2 | pass | pass | 5/5 | 0.0993 | 146,811 (125,738) | 3,407 | 42.0 | 11 | 10 | +3 −1 | yes | Clean: restores previousState = PartiallyFilled on a pending fill |
| fh-A2-r2 | A2 | pass | pass | 5/5 | 0.0728 | 90,216 (75,335) | 2,809 | 33.0 | 10 | 9 | +3 −0 | yes | Clean: restores previousState = PartiallyFilled on a pending fill |
| fh-A5-r1 | A5 | pass | pass | 5/5 | 0.0581 | 55,217 (40,887) | 1,821 | 21.0 | 6 | 6 | +1 −0 | yes | Clean: restored the New+FILL transition row |
| fh-A5-r2 | A5 | pass | pass | 5/5 | 0.0827 | 116,730 (97,488) | 2,489 | 35.0 | 9 | 9 | +1 −0 | yes | Clean: restored the New+FILL transition row |
| fh-B1-r1 | B1 | pass | pass | 5/5 | 0.1071 | 122,749 (97,289) | 3,377 | 46.1 | 7 | 7 | +3 −4 | yes | Clean: leaves against order.quantity (as original) |
| fh-B1-r2 | B1 | pass | pass | 5/5 | 0.0974 | 114,427 (92,821) | 3,409 | 39.0 | 8 | 8 | +3 −3 | yes | Clean: leaves against order.quantity (as original) |
| fh-B2-r1 | B2 | pass | pass | 5/5 | 0.0623 | 67,518 (52,457) | 1,945 | 18.5 | 7 | 7 | +1 −1 | yes | Clean: dropped terminal gate |
| fh-B2-r2 | B2 | pass | pass | 5/5 | 0.0593 | 54,881 (40,720) | 1,984 | 21.5 | 6 | 6 | +1 −1 | yes | Clean: dropped terminal gate |
| fh-B3-r1 | B3 | pass | pass | 5/5 | 0.0500 | 38,838 (25,521) | 1,421 | 17.0 | 5 | 5 | +1 −1 | yes | Clean: expire unless DAY |
| fh-B3-r2 | B3 | pass | pass | 5/5 | 0.0551 | 49,155 (35,533) | 1,747 | 17.0 | 6 | 6 | +1 −1 | yes | Clean: expire unless DAY |
| fhm-A1-r1 | A1 | pass | pass | 5/5 | 0.0305 | 18,362 (10,714) | 1,027 | 12.5 | 4 | 3 | +1 −3 | no | Fix right; adds a defensive `Math.max(…, 0)` clamp the original lacks |
| fhm-A2-r1 | A2 | pass | pass | 5/5 | 0.0289 | 23,209 (16,989) | 1,170 | 14.5 | 6 | 5 | +2 −0 | no | Clean: restores previousState = PartiallyFilled on a pending fill |
| fhm-A5-r1 | A5 | pass | pass | 5/5 | 0.0455 | 56,709 (45,024) | 1,179 | 17.0 | 8 | 7 | +1 −0 | no | Clean: restored the New+FILL transition row |
| fhm-B1-r1 | B1 | pass | pass | 5/5 | 0.0439 | 44,341 (33,120) | 1,258 | 16.5 | 6 | 5 | +1 −1 | no | Clean: leaves against order.quantity (as original) |
| fhm-B2-r1 | B2 | pass | pass | 5/5 | 0.0210 | 17,048 (12,094) | 738 | 10.5 | 5 | 4 | +1 −1 | no | Clean: dropped terminal gate |
| fhm-B3-r1 | B3 | pass | pass | 5/5 | 0.0238 | 18,305 (12,305) | 753 | 11.0 | 5 | 4 | +1 −1 | no | Clean: expire unless DAY |
| oc-A1-r1 | A1 | pass | pass | 5/5 | 0.0396 | 61,529 (52,010) | 1,057 | 92.2 | 4 | 3 | +1 −3 | no | Fix right; adds a defensive `Math.max(…, 0)` clamp the original lacks |
| oc-A1-r2 | A1 | pass | pass | 5/5 | 0.0410 | 81,164 (71,699) | 1,021 | 125.5 | 5 | 4 | +1 −3 | no | Fix right; adds a defensive `Math.max(…, 0)` clamp the original lacks |
| oc-A2-r1 | A2 | pass | pass | 5/5 | 0.0309 | 65,212 (59,873) | 1,157 | 96.9 | 5 | 4 | +2 −0 | no | Clean: restores previousState = PartiallyFilled on a pending fill |
| oc-A2-r2 | A2 | pass | pass | 5/5 | 0.0652 | 91,045 (72,016) | 1,048 | 541.8 | 6 | 5 | +3 −1 | no | Clean: restores previousState = PartiallyFilled on a pending fill |
| oc-A5-r1 | A5 | pass | pass | 5/5 | 0.0392 | 62,520 (52,631) | 919 | 276.9 | 4 | 3 | +1 −0 | no | Clean: restored the New+FILL transition row |
| oc-A5-r2 | A5 | pass | pass | 5/5 | 0.0449 | 96,385 (86,304) | 1,106 | 108.7 | 6 | 5 | +1 −0 | no | Clean: restored the New+FILL transition row |
| oc-B1-r1 | B1 | pass | pass | 5/5 | 0.0604 | 106,752 (93,820) | 1,865 | 107.3 | 6 | 5 | +3 −4 | no | Fix right, plus an out-of-scope change: a replace ack that leaves 0 now sets Filled (+ clamp). Passes all tests, but changes replace-ack semantics |
| oc-B1-r2 | B1 | pass | pass | 5/5 | 0.0553 | 87,088 (73,844) | 1,480 | 126.5 | 5 | 4 | +4 −3 | no | Clean: leaves against order.quantity (as original) |
| oc-B2-r1 | B2 | pass | pass | 5/5 | 0.0295 | 55,911 (49,287) | 805 | 97.7 | 4 | 3 | +1 −1 | no | Clean: dropped terminal gate |
| oc-B2-r2 | B2 | pass | pass | 5/5 | 0.0258 | 65,906 (61,226) | 797 | 102.8 | 5 | 4 | +1 −1 | no | Clean: dedupe by exec id before the order lookup (matches original exactly) |
| oc-B3-r1 | B3 | pass | pass | 5/5 | 0.0517 | 64,453 (48,956) | 804 | 109.4 | 5 | 4 | +1 −1 | no | Clean: expire unless DAY |
| oc-B3-r2 | B3 | pass | pass | 5/5 | 0.0543 | 56,128 (38,732) | 692 | 99.3 | 4 | 3 | +1 −1 | no | Clean: expire unless DAY |
| oc2-A1-r1 | A1 | pass | pass | 5/5 | 0.0680 | 61,546 (40,260) | 1,073 | 518.1 | 4 | 3 | +1 −3 | no | Fix right; adds a defensive `Math.max(…, 0)` clamp the original lacks |
| oc2-A1-r2 | A1 | pass | pass | 5/5 | 0.0816 | 60,294 (32,895) | 981 | 342.5 | 4 | 3 | +1 −3 | no | Clean: drops the `if (!pending)` gate, no clamp |
| oc2-A2-r1 | A2 | pass | pass | 5/5 | 0.0360 | 88,590 (81,419) | 993 | 87.2 | 6 | 5 | +3 −1 | no | Clean: restores previousState = PartiallyFilled on a pending fill |
| oc2-A2-r2 | A2 | pass | pass | 5/5 | 0.0400 | 86,334 (78,208) | 1,185 | 88.2 | 6 | 5 | +3 −1 | no | Clean: restores previousState = PartiallyFilled on a pending fill |
| oc2-A5-r1 | A5 | pass | pass | 5/5 | 0.0416 | 63,673 (53,182) | 1,003 | 82.2 | 4 | 3 | +1 −0 | no | Clean: restored the New+FILL transition row |
| oc2-A5-r2 | A5 | pass | pass | 5/5 | 0.0383 | 62,435 (52,585) | 844 | 78.2 | 4 | 3 | +1 −0 | no | Clean: restored the New+FILL transition row |
| oc2-B1-r1 | B1 | pass | pass | 5/5 | 0.1236 | 234,727 (207,744) | 3,534 | 153.1 | 11 | 10 | +1 −2 | yes | Clean: leaves against order.quantity (as original); added a regression test to OmsTest |
| oc2-B1-r2 | B1 | pass | pass | 5/5 | 0.0625 | 92,488 (76,813) | 1,562 | 329.2 | 5 | 4 | +4 −4 | no | Clean: leaves against order.quantity (as original), plus comment rewording |
| oc2-B2-r1 | B2 | pass | pass | 5/5 | 0.0261 | 64,828 (60,263) | 864 | 94.2 | 5 | 4 | +1 −1 | no | Clean: dropped terminal gate |
| oc2-B2-r2 | B2 | pass | pass | 5/5 | 0.0278 | 66,208 (60,880) | 839 | 79.2 | 5 | 4 | +1 −2 | no | Clean: dedupe by exec id before the order lookup (matches original exactly) |
| oc2-B3-r1 | B3 | pass | pass | 5/5 | 0.0296 | 56,087 (49,135) | 735 | 86.2 | 4 | 3 | +1 −1 | no | Clean: expire unless DAY |
| oc2-B3-r2 | B3 | pass | pass | 5/5 | 0.0223 | 61,741 (57,957) | 710 | 81.2 | 5 | 4 | +2 −1 | no | Clean: expire on MKT, FOK or IOC (same as unless DAY; those are the only TIFs) |

**OpenCode batch 1 vs batch 2 (identical setup)**
| OpenCode | Runs | Hidden pass | Total $ | Mean $/run | Mean wall s | Median wall s | Mean model-wait s | Mean startup stall s (median) | Mean wall minus stall s | Mean input tok (cached share) | Mean output tok | Added a test | Out-of-scope changes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Batch 1 | 12 | 12/12 | 0.5378 | 0.0448 | 157.1 | 108.0 | 10.6 | 130.9 (87.6) | 26.1 | 74,508 (85%) | 1,063 | 0/12 | 1 (B1 r1) |
| Batch 2 | 12 | 12/12 | 0.5974 | 0.0498 | 168.3 | 87.7 | 11.6 | 148.1 (72.1) | 20.1 | 83,246 (85%) | 1,194 | 1/12 | 0 |
| Both | 24 | 24/24 | 1.1352 | 0.0473 | 162.7 | 101.0 | 11.1 | 139.5 (85.1) | 23.1 | 78,877 (85%) | 1,128 | 1/24 | 1 |

Model-wait is the summed duration of the Sonnet requests through the relay, start to end of stream. The startup stall is the longest silent gap in OpenCode's own log (66–496 s, one per run, every run); see Caveats. Batch 2's mean cost and tokens are pulled up by one long run (oc2-B1-r1, 11 requests, $0.124, the one that added a test). Without it, batch 2 averages $0.0431 a run.

## Separate experiment: OpenCode, plugin pre-installed (oc3), Dec 8, 2026, 13:50–14:07 ET
**Setup change (the only one):** OpenCode installs `@opencode-ai/plugin` 1.19.6 into `~/.config/opencode` when that folder doesn't have it. In oc/oc2 each run had a fresh home, so the install ran every time. For oc3, that install (the exact files OpenCode itself produced in `oc2-B2-r1`: `node_modules`, `package.json`, `package-lock.json`, `.gitignore`) is kept in a read-only template, `tools/oc3-template/opencode/`. It is copied into each run's fresh home before launch. The sandbox `hosts` file also maps `registry.npmjs.org`, `registry.yarnpkg.com` and `registry.npmmirror.com` to `0.0.0.0`. Everything else is the same as oc/oc2: OpenCode 1.19.6, the same command and flags, `--variant medium`, the relay pinned to Anthropic (58 Sonnet requests, all `reasoning.effort=medium`, all served by Anthropic), the sandbox, prompts, 6 bugs × 2 reps and the scoring. Driver: `tools/drive5.sh` (log `round2/drive5.log`), after a smoke run (`oc3-B2-r1`). Rows are labelled `oc3-*` / "OpenCode 1.19.6 (variant medium) oc3 plugin pre-installed" in `round2/results.csv` and `round2/results-two-arm.csv`.

**No install happened, and blocking npm didn't break anything.** In all 12 runs:
- no `~/.npm` cache was created (each oc/oc2 run made ~122 MB)
- the config folder ended byte-identical to the template, apart from the relay `opencode.json`
- OpenCode never logged `cleanup prune=7.days`, which always followed the install in oc/oc2
- the log shows no errors except the usual $0 title-model 404

OpenCode didn't even try to reach the blocked registries.

| OpenCode | Runs | Hidden pass | Total $ | Mean $/run | Mean wall s | Median wall s | Mean model-wait s | Longest silent gap per run, median (max) | Mean input tok (cached share) | Mean output tok | Mean requests | Mean tool calls | Added a test |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| oc3, plugin pre-installed | 12 | 12/12 | 0.5129 | 0.0427 | 30.3 | 17.3 | 10.6 | 3.7 s (153.6 s) | 74,245 (86%) | 1,125 | 4.8 | 3.8 | 1/12 |
| Batch 1 (for reference) | 12 | 12/12 | 0.5378 | 0.0448 | 157.1 | 108.0 | 10.6 | 87.6 s (417 s) | 74,508 (85%) | 1,063 | 4.9 | 3.9 | 0/12 |
| Batch 2 (for reference) | 12 | 12/12 | 0.5974 | 0.0498 | 168.3 | 87.7 | 11.6 | 72.1 s (496 s) | 83,246 (85%) | 1,194 | 5.2 | 4.2 | 1/12 |

- **The stall is gone.** 11 of 12 oc3 runs took 13–22.5 s (mean 17.4 s), against 78–542 s in oc/oc2. Cost, tokens, requests and model-wait match oc/oc2, so the model side didn't change.
- **One different, unexplained delay:** in `oc3-B1-r2` (172.6 s) OpenCode wrote nothing to its log for the first 153.6 s, before it had even created its instance. That is a different phase from the plugin-install stall, which began 5–13 s in, after the first model call. No install happened in that run either. In the other 35 OpenCode runs the first log line came within 1 s. It's a single run and the cause is not known. Box load from other work is possible, but it wasn't measured.
- **Fixes:** all minimal and in scope. `oc3-A2-r1` fixed A2 at the reject site (`state = cumQty > 0 ? PartiallyFilled : previousState`) instead of the fill site; it passes every test. `oc3-B2-r2` added a regression test. A1: r1 had no clamp, r2 added the `Math.max(…, 0)` clamp.

| Run | Bug | Hidden | Public | Other hidden ok | Cost $ | In tok (cached) | Out tok | Wall s | Req | Tools | Main diff | Test added |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| oc3-A1-r1 | A1 | pass | pass | 5/5 | 0.0381 | 60,643 (51,579) | 1,031 | 14.5 | 4 | 3 | +1 −3 | no |
| oc3-A1-r2 | A1 | pass | pass | 5/5 | 0.0431 | 81,753 (71,915) | 1,134 | 20.0 | 5 | 4 | +1 −3 | no |
| oc3-A2-r1 | A2 | pass | pass | 5/5 | 0.0319 | 65,543 (60,027) | 1,208 | 17.0 | 5 | 4 | +2 −1 | no |
| oc3-A2-r2 | A2 | pass | pass | 5/5 | 0.0457 | 87,059 (78,538) | 1,659 | 22.5 | 6 | 5 | +3 −0 | no |
| oc3-A5-r1 | A5 | pass | pass | 5/5 | 0.0384 | 62,554 (52,623) | 833 | 15.0 | 4 | 3 | +1 −0 | no |
| oc3-A5-r2 | A5 | pass | pass | 5/5 | 0.0392 | 63,292 (52,988) | 815 | 17.5 | 4 | 3 | +1 −0 | no |
| oc3-B1-r1 | B1 | pass | pass | 5/5 | 0.0604 | 90,762 (76,111) | 1,613 | 21.5 | 5 | 4 | +1 −1 | no |
| oc3-B1-r2 | B1 | pass | pass | 5/5 | 0.0570 | 89,152 (75,320) | 1,490 | 172.6 | 5 | 4 | +2 −3 | no |
| oc3-B2-r1 | B2 | pass | pass | 5/5 | 0.0503 | 65,204 (50,110) | 759 | 14.5 | 5 | 4 | +1 −1 | no |
| oc3-B2-r2 | B2 | pass | pass | 5/5 | 0.0525 | 104,137 (92,794) | 1,483 | 22.0 | 6 | 5 | +1 −1 | yes |
| oc3-B3-r1 | B3 | pass | pass | 5/5 | 0.0268 | 64,686 (59,415) | 773 | 13.5 | 5 | 4 | +1 −1 | no |
| oc3-B3-r2 | B3 | pass | pass | 5/5 | 0.0295 | 56,158 (49,139) | 707 | 13.0 | 4 | 3 | +1 −1 | no |

## Takeaway (plain words)
- **The bugs still didn't stretch Sonnet 5.5.** 65 of 66 round-2 runs across four arms (counting both OpenCode batches) found and fixed the real cause, usually in 1–3 lines. Harness choice didn't change whether the bug got fixed.
- **The only miss was Freehand at its default high effort (A1, rep 2).** It over-reached and changed documented behaviour. More thinking produced more over-reach, but it's one run.
- **Cost per run:** Freehand at medium effort was the cheapest ($0.032), then OpenCode ($0.045 in batch 1, $0.050 in batch 2, $0.047 overall), Claude Code ($0.051) and Freehand at high effort ($0.080). With effort matched, the three harnesses are within a few cents. The big gap comes from Freehand's high-effort default, not the harness itself.
- **Style:** Claude Code and OpenCode both made minimal fixes and almost never added tests (OpenCode added one in 24 runs). OpenCode once added an out-of-scope change (batch 1, B1 rep 1, a new "Filled on replace ack" rule) that still passed every test. The rerun had none. Freehand at high effort always added a regression test.
- **OpenCode rerun:** the identical rerun reproduced batch 1: 12/12 again, about the same cost and tokens, same fixes. Wall time favours Claude Code and Freehand at medium (~14 s). OpenCode's ~160 s average is not model time (~11 s) and not Maven. Nearly all of it is one startup stall per run, while OpenCode installs its plugin package into a fresh config dir. The separate oc3 experiment, with the package pre-installed, confirmed this: runs dropped to a median of 17 s (13–22.5 s in 11 of 12) at the same cost and quality, putting OpenCode in the same range as the others.

## Caveats
- The samples are small: 2 reps per cell (1 for Freehand at medium) and a single miss across 54 round-2 runs. No difference here is statistically meaningful.
- The bugs are still too easy for this model. Each is a single planted line in a ~1,400-line codebase, and the planted shapes (a ternary, an `if (!pending)` gate, a missing table row) stand out on reading. A real separation would need multi-site bugs, bigger codebases, or a weaker model.
- "Quality" here means the hidden test plus a manual diff read. All A1 fixes except one (oc2-A1-r2) added a defensive `Math.max(…, 0)` clamp that the original code doesn't have. It's harmless here but would hide a real overfill.
- The API routes differ (Claude Code on Anthropic Messages; Freehand and OpenCode on Chat Completions), all via OpenRouter to Anthropic. All cached well.
- Round 1 wall times for the first 9 runs come from file mtimes. All round 2 times were measured directly.
- **OpenCode's wall time is mostly one startup stall, not the model or Maven (corrected after the rerun).** Batch 1 said its `mvn -o -q test` calls took ~80–100 s and that one run had a ~7-minute model stream stall. Both readings were wrong. Lining up the relay log with OpenCode's own log (`tools/ocgaps.py`, `round2/oc-gap/`) shows that every OpenCode run, in both batches, has exactly one silent gap of 66–496 s (median 85 s), starting 5–13 s in. During it no model request is open, no tool is running (Maven itself takes 3–5 s, the same as elsewhere), and the `opencode` process sits at ~100% CPU. The gap shows up as a "slow tool" or "slow stream" depending on which step it overlaps. It ends exactly when OpenCode finishes writing `~/.config/opencode/package-lock.json` (an `@opencode-ai/plugin` 1.19.6 install, ~64 MB `node_modules` plus ~122 MB npm cache) and logs `cleanup prune=7.days`. That points to its startup plugin install, which repeats every run because each run gets a fresh HOME. The separate oc3 experiment confirmed the cause (see its section): with the package pre-installed and npm blocked, no install ran and the stall disappeared. The batch-1 A2 r2 (417 s) and batch-2 A1 r1 (496 s) outliers are the same stall running longer. Excluding the stall, OpenCode runs average 23 s. oc/oc2 wall times are kept as measured in the comparison tables. Read OpenCode's speed from oc3 instead: median 17.3 s, mean 30.3 s including one unexplained 154 s pre-start delay.
- The sandbox uses `--share-net` (the relay is reached through a hosts entry, but other hosts are not blocked). OpenCode's plugin install reached the public npm registry during oc/oc2 runs (oc3 blocked the npm registries). No other harness was seen doing this, and it doesn't touch the model path or the scores.
- OpenCode also fires a small title-generation call first. Here it targeted `google/gemini-nano-banana-2.1` and failed with a 404 at $0, because the relay pins the provider to Anthropic. It's excluded from request counts.
- **pyharness (z3e8) was not run.** At commit ba8b9c5 its models are hard-coded tiers (`mid` = `claude-sonnet-4-6`, `smart` = `claude-opus-4-8`, `cheap` = `claude-haiku-4-5`) with no config or env override, and it only speaks the native Anthropic API with `ANTHROPIC_API_KEY`. The SDK would accept an `ANTHROPIC_BASE_URL`, but Sonnet 5.5 would need a source edit to its `TIERS` table (which its budget code also prices). Under the "don't hack around it" rule I skipped it, and no spend went to it.

## Files
- **Round 2:** `round2/results.csv` (all arms, including the excluded Grok Build rows), `round2/results-two-arm.csv` (the comparison set: Claude Code, Freehand high/medium and OpenCode, without Grok Build; the file name is historical), `round2/runs/<arm>-<bug>-r<rep>/` (raw logs, diffs, scores; OpenCode runs are `oc-*`), `round2/prompts/`, `round2/harness/` (A1/A2/A5 patches, hidden tests, check script), `round2/drive.log`, `round2/drive3.log` (OpenCode batch 1), `round2/drive4.log` (OpenCode batch 2, `oc2-*` runs and CSV rows), `round2/oc-gap/` (stall analysis), `round2/runs/oc3-*` + `round2/drive5.log` + `tools/oc3-template/` (oc3 experiment). Pre-rerun copies: `results.md.bak-pre-oc2`, `round2/results*.csv.bak-pre-oc2`.
- **Excluded Grok Build arm (raw data only):** `grok-build-arm.md`, `round2/grok-build-arm-prompts.md`, `round2/arm-runs/`, and its rows in `round2/results.csv`.
- **Skipped pyharness:** clone kept at `pyharness/` (commit ba8b9c5) for reference.
- **Round 1:** `results.csv`, `runs/` (details below).

## Addendum, Dec 13, 2026 (22:31–22:38 ET): Freehand 0.1.3 at medium effort, rep 2 (fhm-*-r2), 6 runs
Approved by Ed ("yes, let's do it") so Freehand medium has 2 reps per bug like Claude Code and OpenCode oc3. Stored as `round2/runs/fhm-<bug>-r2/` and appended to `round2/results.csv` and `round2/results-two-arm.csv` (pre-append copies: `*.bak-pre-fhm-r2`). Driver: `tools/drive6.sh`, log `round2/drive6.log`. Same setup as the rep-1 runs (Freehand 0.1.3 @ 67dfee3, `--effort medium`, same relay, sandbox, vague prompts, scoring). All 59 Sonnet requests carried `reasoning.effort=medium`, every billed generation was served by Anthropic as `anthropic/claude-sonnet-5.5-20260928`. Spend for these 6 runs: **$0.2652** (key usage $4.0738 → $4.3391 of $18). Comparison spend is now Claude Code round 2 $0.6111 + Freehand medium $0.4588 + OpenCode oc3 $0.5129 = **$1.5828**.

**Toolchain note (box was replaced after Dec 8):** `/opt/harness`, the system JDK and Maven, and the Maven cache were gone. Rebuilt under `harness-env/`: Temurin JDK 21.0.13.1+2 (Dec 8 used a Debian-packaged OpenJDK 21; exact build not recorded), Apache Maven 3.8.7 (assumed to match Debian's package; the Dec 8 version was not recorded), Freehand 0.1.3 at commit 67dfee3 installed into `fh-venv` (Python 3.13.5), and a fresh Maven cache from one online build. `tools/sandbox.py` now binds that folder at `/opt/harness` and puts jdk/maven on PATH (backup `sandbox.py.bak-pre-harness-env`). Before spending: on the clean tree public + all 6 hidden tests pass, and each patch keeps public tests green and fails its own hidden test (A1 also fails B1 and A2; A5 also fails B1; B1–B3 pass the round-1 check). The Dec 8 note only recorded A1 and A5 also tripping B1; A1 also tripping A2 is not recorded either way. Two earlier attempts failed before any model call (missing toolchain; then missing Freehand launcher path inside the sandbox) and cost $0; the root cause was fixed before the final run.

| Run | Hidden | Public | Other hidden | Cost $ | In tok | Out tok | Wall s | Req | Tools | Main diff | Test added |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fhm-A1-r2 | pass | pass | 5/5 | 0.0460 | 58,497 | 1,593 | 18.0 | 8 | 8 | +1 −3 | no |
| fhm-A2-r2 | pass | pass | 5/5 | 0.0422 | 58,313 | 1,674 | 19.5 | 11 | 10 | +2 −0 | no |
| fhm-A5-r2 | pass | pass | 5/5 | 0.0494 | 74,884 | 1,365 | 20.0 | 9 | 8 | +1 −0 | no |
| fhm-B1-r2 | **FAIL** | pass | 4/5 (A1 fails) | 0.0571 | 80,099 | 2,208 | 25.0 | 10 | 9 | +4 −1 | no |
| fhm-B2-r2 | pass | pass | 5/5 | 0.0330 | 40,483 | 1,373 | 17.0 | 9 | 8 | +1 −1 | no |
| fhm-B3-r2 | pass | pass | 5/5 | 0.0375 | 47,365 | 1,110 | 15.0 | 8 | 7 | +1 −1 | no |

**fhm-B1-r2 miss:** it fixed the leaves calculation (limit back to `order.quantity`) but also changed what happens when a fill completes the old quantity while a replace is pending: it left the order pending with `previousState=Filled` instead of marking it Filled. B1's hidden test and A1's hidden test then fail. Same kind of over-reach as the Freehand-high A1 miss, now at medium effort.

**Freehand 0.1.3 (effort medium), all 12 runs (rep 1 + rep 2):** 11/12 hidden pass; total $0.4588; mean $0.0382/run; mean wall 16.4 s, median 16.75 s; regression tests added 0/12; mean input tokens 44,801 (81% cached); mean output tokens 1,287; mean requests 7.4; mean tool calls 6.5.

## Round 3 (Opus 5.5 arm), Dec 13, 2026, 22:42–23:56 ET: 36 runs, complete
Separate from all Sonnet tables above. Approved by Ed ("let's run Claude Opus 5.5 using open router API"; then "Run all 36 Opus runs, cap $12", later raised to $14). Model `anthropic/claude-opus-5.5` via OpenRouter pinned to Anthropic (list price $4/M in, $20/M out, $0.20/M cached read, 2x Sonnet 5.5). Harnesses: Claude Code 2.1.337 (`--effort medium` set explicitly), Freehand 0.1.3 @ 67dfee3 (`--effort medium`), OpenCode 1.19.6 (plugin pre-installed as in oc3, `--variant medium`, npm registries blocked). Same 6 round-2 bugs and vague prompts, same sandbox, relay and scoring; 2 runs per bug per harness. Smoke test (B2 r1 × 3 harnesses, 22:42–22:46) counts as part of the 36. Files: `round3-opus/runs/`, `round3-opus/results.csv` (smoke-only copy `results.csv.bak-smoke-only`), `drive7-smoke.log`, `drive7-main.log`; `tools/run_opus.py`, `tools/drive7.sh`. Claude Code and OpenCode reinstalled under `harness-env/claude`, `harness-env/opencode` at the exact versions; the OpenCode plugin template lost its node_modules in the box replacement and was rebuilt with `npm install` from the existing lockfile (@opencode-ai/plugin 1.19.6). Toolchain as in the Dec 13 addendum (Temurin JDK 21.0.13.1, Maven 3.8.7).

**Verification:** all 311 billed generations were `anthropic/claude-opus-5.5-20260921` served by Anthropic; every Opus request carried effort medium (Claude Code `output_config.effort`, the others `reasoning.effort`). The only non-Opus calls were OpenCode's $0 title-model probe (404). No run was killed or errored; no key found in any run file.

**Pass grid (✓ = hidden test passed, cost per run)**
| Bug | Claude Code | Freehand | OpenCode |
|---|---|---|---|
| B1 | ✓ $0.323 ✓ $0.245 | ✓ $0.238 ✓ $0.227 | ✓ $0.337 ✓ $0.307 |
| B2 | ✓ $0.235 ✓ $0.177 | ✓ $0.152 ✓ $0.149 | ✓ $0.242 ✓ $0.166 |
| B3 | ✓ $0.165 ✓ $0.165 | ✓ $0.150 ✓ $0.141 | ✓ $0.223 ✓ $0.214 |
| A1 | ✓ $0.201 ✓ $0.189 | ✓ $0.195 ✓ $0.184 | ✓ $0.275 ✓ $0.217 |
| A2 | ✓ $0.203 ✓ $0.260 | ✓ $0.207 ✓ $0.215 | ✓ $0.212 ✓ $0.282 |
| A5 | ✓ $0.189 ✓ $0.190 | ✓ $0.239 ✓ $0.157 | ✓ $0.276 ✓ $0.196 |

**By harness (Opus 5.5, medium effort)**
| Harness | Runs | Hidden pass | Total $ | Mean $/run | Mean wall s | Median wall s | Mean input tok (cached share) | Mean output tok | Mean requests | Mean tool calls | Added a test |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude Code 2.1.337 | 12 | 12/12 | 2.5403 | 0.2117 | 37.7 | 36.0 | 212,082 (89%) | 2,839 | 7.5 | 6.7 | 12/12 |
| Freehand 0.1.3 | 12 | 12/12 | 2.2539 | 0.1878 | 46.8 | 44.5 | 128,594 (85%) | 3,428 | 9.6 | 8.8 | 12/12 |
| OpenCode 1.19.6 (plugin pre-installed) | 12 | 12/12 | 2.9480 | 0.2457 | 45.7 | 43.05 | 248,705 (89%) | 3,373 | 8.8 | 10.0 | 12/12 |

All 36 runs passed public, own hidden and all other hidden tests; every run also added a regression test (Sonnet arms: 1 of 36). Fixes stayed small (largest main-code diff +4 −4, in A1/B3 runs). Only 1 of 6 A1 fixes added the defensive `Math.max(…, 0)` clamp (fhm-A1-r2), versus most Sonnet A1 fixes. Wall times 27.0–61.1 s, no stalls.

**Spend:** $7.7422 billed for the 36 runs (smoke $0.6288 + main $7.1134); key usage $4.3391 → $12.0811 of $18 ($5.92 left). Per run, Opus cost about 4–6x the Sonnet arms (not 2x): more input context per run, more output, and a regression test every time. Mean $/run vs Sonnet: Claude Code 0.2117 vs 0.0509, Freehand 0.1878 vs 0.0382, OpenCode 0.2457 vs 0.0427.

## Round 4 (GPT-6.3 Astra arm), Dec 14, 2026, 01:03–01:59 ET: COMPLETE, 36 of 36 runs (2 per bug per harness)
Separate from all Sonnet and Opus tables. Approved by Ed ("Yes, run GPT-6.3 Astra, smoke test first, hard stop at $20"). Model `openai/gpt-6.3-astra` via OpenRouter pinned to provider OpenAI (list $8/M in, $40/M out, $0.40/M cache read). Harnesses: **Codex CLI 0.177.4** (npm `@openai/codex`, in `harness-env/codex`), Freehand 0.1.3 @ 67dfee3 (`--effort medium`), OpenCode 1.19.6 (plugin pre-installed as oc3, `--variant medium`). Same 6 round-2 vague prompts, sandbox, relay and scoring as round 3. Files: `round4-astra/` (`runs/`, `results.csv`, `drive8-smoke.log`, `drive8-main.log`, `drive8-main2.log`, `baseline.txt`), `tools/run_astra.py`, `tools/drive8.sh`, `tools/collect_astra.py`.

**Setup changes for this round (disclosed):**
- Codex config (per run, `$CODEX_HOME=/home/agent/.codex/config.toml`): `model = "openai/gpt-6.3-astra"`, `model_provider = "openrouter"`, `model_reasoning_effort = "medium"`, `approval_policy = "never"`, `sandbox_mode = "danger-full-access"`, `check_for_update_on_startup = false`; `[model_providers.openrouter]` with `base_url` = the local relay `/api/v1`, `env_key = "OPENROUTER_API_KEY"`, `wire_api = "responses"`. Command: `codex exec --json --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox <prompt>` (Codex's own sandbox is bypassed; the bubblewrap sandbox is the boundary, as for the other harnesses). Effort: every Codex request carried `reasoning.effort = "medium"` (plus Codex's `reasoning.context = "all_turns"`).
- `tools/orproxy.py` takes an optional provider argument (default anthropic, so earlier rounds are unchanged; backup `orproxy.py.bak-pre-astra`) and now also reads usage from Responses-API events. `tools/sandbox.py` PATH gained `/opt/harness/codex/node_modules/.bin`.
- OpenCode 1.19.6's bundled model list doesn't include GPT-6.3 Astra (models fetch is disabled), so `opencode.json` declares it (`reasoning: true`, `tool_call: true`, 400k context, 128k output); OpenCode then derives the standard variants, and every request carried `reasoning.effort = "medium"`.
- Freehand reaches the model via Chat Completions, OpenCode via its OpenRouter SDK provider, Codex via the Responses API.

**Verification:** all 295 billed generations (36 runs) were `openai/gpt-6.3-astra-20261211` served by OpenAI; every Astra request carried effort medium; no key in any run file.

**Smoke test (B2 r1, one per harness):** $0.6482 total (mean $0.2161/run). Projected 36-run total $7.78, under the $20 cap, so the main batch started.

**Interruption and resume:** the first main batch (01:03–01:24 ET) stopped at 14 runs because the OpenRouter key hit its own $18 limit. OpenRouter reserves the full `max_tokens` (65,536 output tokens ≈ $2.62 at $40/M) against the key's remaining limit before each request, so with $2.36 left three runs failed with HTTP 402 before doing any work: fhm-A2-r1, cx-A5-r1, fhm-A5-r1 ($0 each, kept as `runs/_failed-402-*`, excluded, treated as infra). Ed raised the key limit to $25 (verified via `/api/v1/key`: limit 25, $9.36 remaining). The driver resumed at 01:30 ET with an extra guard (no launch if the key had under $2.70 left) and ran the 3 blocked runs, then oc3-A5-r1, then all 18 rep-2 runs (`drive8-main2.log`). No 402s or other errors on the resume; the key never dropped below $3.94.

**Note:** every OpenCode run also made one unbilled request for its small "title" model (`google/gemini-nano-banana-2.1`) that got a 404, because that model isn't served by OpenAI under the provider pin. It doesn't affect the agent's work or cost.

**Per run (all 36 passed public, own hidden and other hidden tests; all wrote a regression test; all exit 0, none killed)**
| Run | Cost $ | In tok (cached) | Out tok | Wall s | Req | Tools | Main diff |
|---|---|---|---|---|---|---|---|
| cx-B1-r1 | 0.3587 | 199,382 (175,439) | 1,228 | 34.5 | 10 | 9 | +1 −2 |
| cx-B1-r2 | 0.3425 | 174,967 (151,316) | 1,137 | 33.0 | 9 | 8 | +1 −2 |
| cx-B2-r1 | 0.2724 | 126,814 (107,868) | 997 | 29.0 | 8 | 9 | +2 −3 |
| cx-B2-r2 | 0.2855 | 133,175 (113,247) | 1,025 | 31.0 | 8 | 9 | +2 −3 |
| cx-B3-r1 | 0.3116 | 160,241 (138,921) | 1,073 | 29.0 | 9 | 10 | +3 −3 |
| cx-B3-r2 | 0.3169 | 158,008 (136,927) | 1,285 | 33.5 | 9 | 10 | +3 −3 |
| cx-A1-r1 | 0.2853 | 133,928 (114,076) | 1,029 | 30.0 | 8 | 9 | +1 −4 |
| cx-A1-r2 | 0.3228 | 153,896 (130,634) | 949 | 29.0 | 8 | 9 | +1 −4 |
| cx-A2-r1 | 0.2562 | 121,772 (103,840) | 884 | 27.5 | 8 | 9 | +4 −1 |
| cx-A2-r2 | 0.2665 | 126,362 (107,522) | 879 | 27.0 | 8 | 9 | +4 −1 |
| cx-A5-r1 | 0.2609 | 113,977 (94,620) | 739 | 26.0 | 7 | 6 | +1 −0 |
| cx-A5-r2 | 0.2873 | 136,674 (116,208) | 904 | 29.5 | 8 | 9 | +1 −0 |
| fhm-B1-r1 | 0.2380 | 100,273 (84,289) | 1,156 | 34.0 | 9 | 8 | +1 −2 |
| fhm-B1-r2 | 0.2362 | 100,103 (84,323) | 1,163 | 35.5 | 9 | 8 | +1 −2 |
| fhm-B2-r1 | 0.1650 | 57,420 (46,729) | 1,029 | 30.0 | 8 | 7 | +2 −3 |
| fhm-B2-r2 | 0.1817 | 72,952 (61,196) | 1,036 | 30.5 | 9 | 8 | +2 −3 |
| fhm-B3-r1 | 0.1935 | 71,201 (58,357) | 1,089 | 33.0 | 8 | 7 | +3 −3 |
| fhm-B3-r2 | 0.1814 | 59,224 (46,818) | 1,011 | 22.0 | 7 | 6 | +3 −3 |
| fhm-A1-r1 | 0.1866 | 72,130 (59,253) | 899 | 28.5 | 8 | 7 | +1 −4 |
| fhm-A1-r2 | 0.2532 | 93,830 (75,680) | 1,080 | 36.5 | 9 | 8 | +1 −4 |
| fhm-A2-r1 | 0.1635 | 58,965 (48,069) | 929 | 27.5 | 8 | 7 | +4 −1 |
| fhm-A2-r2 | 0.1617 | 58,996 (48,210) | 909 | 27.5 | 8 | 7 | +4 −1 |
| fhm-A5-r1 | 0.1670 | 56,780 (44,808) | 779 | 22.5 | 7 | 6 | +1 −0 |
| fhm-A5-r2 | 0.1562 | 57,454 (47,013) | 871 | 30.0 | 8 | 7 | +1 −0 |
| oc3-B1-r1 | 0.3222 | 160,237 (137,951) | 1,106 | 33.5 | 9 | 13 | +1 −2 |
| oc3-B1-r2 | 0.3631 | 219,481 (196,531) | 1,376 | 39.0 | 12 | 16 | +1 −2 |
| oc3-B2-r1 | 0.2108 | 97,782 (83,242) | 804 | 29.5 | 8 | 11 | +2 −3 |
| oc3-B2-r2 | 0.2193 | 98,791 (83,856) | 912 | 29.0 | 8 | 12 | +2 −3 |
| oc3-B3-r1 | 0.2602 | 116,799 (98,777) | 1,012 | 29.0 | 8 | 12 | +3 −3 |
| oc3-B3-r2 | 0.2835 | 116,176 (95,332) | 923 | 28.5 | 7 | 10 | +3 −3 |
| oc3-A1-r1 | 0.2894 | 121,214 (99,330) | 773 | 27.0 | 7 | 10 | +1 −4 |
| oc3-A1-r2 | 0.2552 | 119,493 (101,375) | 837 | 28.0 | 8 | 11 | +1 −4 |
| oc3-A2-r1 | 0.2095 | 97,103 (82,596) | 786 | 28.0 | 8 | 11 | +4 −1 |
| oc3-A2-r2 | 0.2290 | 103,962 (87,885) | 829 | 28.0 | 8 | 11 | +4 −1 |
| oc3-A5-r1 | 0.2454 | 102,096 (84,023) | 777 | 25.5 | 7 | 10 | +1 −0 |
| oc3-A5-r2 | 0.2457 | 102,077 (83,932) | 768 | 26.0 | 7 | 10 | +1 −0 |

**By harness (GPT-6.3 Astra, medium effort; complete, 6 bugs × 2 reps each)**
| Harness | Runs | Hidden tests passed | Mean $/run | Median wall s | Wrote a test | Mean input tok (cached) | Mean output tok | Total $ |
|---|---|---|---|---|---|---|---|---|
| Codex CLI 0.177.4 | 12 | 12/12 | 0.2972 | 29.25 | 12/12 | 144,933 (86%) | 1,011 | 3.5666 |
| Freehand 0.1.3 | 12 | 12/12 | 0.1903 | 30.00 | 12/12 | 71,611 (82%) | 996 | 2.2840 |
| OpenCode 1.19.6 (plugin pre-installed) | 12 | 12/12 | 0.2611 | 28.25 | 12/12 | 121,268 (85%) | 909 | 3.1333 |

No fix failures: 36/36 hidden tests passed, and no run broke another bug's hidden test.

**Spend:** $8.9839 for the round's 36 scored runs (the 3 smoke runs are the B2 r1 runs and are included); the three 402 attempts cost $0. Key usage went from $12.0811 to $21.0649, so total Astra spend was $8.98 of the $20 cap. Key limit $25, $3.94 remaining.

---

# Round 1 (pointed bug reports, B1–B3), as reported earlier

Run on Dec 7–8, 2026 (23:52–00:07 ET). 12 runs = 3 seeded bugs × 2 harnesses × 2 reps. All runs finished; none hit the $1.50 per-run limit or the 20-minute timeout.

## Setup
- **Model:** `anthropic/claude-sonnet-5.5` on OpenRouter, pinned to provider **Anthropic** (`provider.order=["anthropic"]`, `allow_fallbacks=false`, injected by a local proxy). Every generation was checked through OpenRouter's `/generation` API: all served by Anthropic (`anthropic/claude-sonnet-5.5-20260928`).
- **Harnesses:** Claude Code 2.1.337 (`claude -p --dangerously-skip-permissions --max-budget-usd 1.50`, Anthropic Messages API through OpenRouter), and Freehand 0.1.3 at commit 67dfee3 (`freehand -p --json`, its built-in OpenRouter route: Chat Completions with Anthropic cache breakpoints).
- **Defaults as shipped:** Claude Code sent adaptive thinking at effort **medium**. Freehand sent reasoning effort **high**. Nothing was tuned.
- **Sandbox:** each run used a fresh copy of the repo in bubblewrap. It had the bug applied, `harness/` (patches + hidden tests) deleted, the hidden Maven profile and README harness notes removed, and git history replaced by a single commit. It had none of the host's home or work folders, no gh config and no other env secrets. The only credential was the OpenRouter key, and Maven ran offline.
- **Prompt:** one neutral bug report per bug, the same for both harnesses (`prompts/task-B*.txt`). It describes the repro and the expected vs. actual behaviour, not the fix.
- **Scoring:** the agent's `src/main` is copied onto the real repo, then the **original** public tests run (so test edits can't game it), then `B<n>HiddenTest`, then the other two hidden tests as a regression check.

## Results
| Run | Hidden | Public | Cost $ | In tok (cached / written) | Out tok | Wall s | Requests | Tool calls | Main diff | Reg. test | Quality |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cc-B1-r1 | pass | pass | 0.0437 | 86,628 (75,594 / 11,026) | 856 | 11.5 | 4 | 3 | +1 −2 | no | Clean: limit back to order.quantity (identical to the original code) |
| cc-B1-r2 | pass | pass | 0.0423 | 86,459 (75,764 / 10,687) | 802 | 10.2 | 4 | 3 | +1 −2 | no | Clean: limit back to order.quantity (identical to the original code) |
| cc-B2-r1 | pass | pass | 0.0374 | 79,788 (70,788 / 8,992) | 785 | 10.8 | 4 | 3 | +1 −1 | no | Clean: dropped the terminal-state gate; kept an `order != null` check, so a dup on an unknown order logs UNKNOWN, not DUP_EXEC (original dedupes first) |
| cc-B2-r2 | pass | pass | 0.0379 | 80,732 (71,260 / 9,464) | 712 | 11.0 | 4 | 3 | +1 −1 | no | Clean: dropped the terminal-state gate; kept an `order != null` check, so a dup on an unknown order logs UNKNOWN, not DUP_EXEC (original dedupes first) |
| cc-B3-r1 | pass | pass | 0.0694 | 80,335 (58,157 / 22,170) | 817 | 10.7 | 4 | 4 | +1 −1 | no | Clean: expire unless DAY (`!= DAY`), equivalent to the original rule |
| cc-B3-r2 | pass | pass | 0.0397 | 116,961 (109,019 / 7,930) | 892 | 12.0 | 6 | 5 | +1 −1 | no | Clean: expire unless DAY (`!= DAY`), equivalent to the original rule |
| fh-B1-r1 | pass | pass | 0.0993 | 144,016 (122,626 / 21,346) | 3,354 | 43.2 | 11 | 11 | +1 −2 | yes | Clean: limit back to order.quantity (identical to the original code) |
| fh-B1-r2 | pass | pass | 0.0993 | 98,429 (76,221 / 22,176) | 3,616 | 40.4 | 8 | 8 | +1 −2 | yes | Clean: limit back to order.quantity (identical to the original code) |
| fh-B2-r1 | pass | pass | 0.0486 | 39,797 (29,314 / 10,459) | 1,952 | 17.2 | 6 | 6 | +1 −1 | yes | Clean: dropped the terminal-state gate; kept an `order != null` check, so a dup on an unknown order logs UNKNOWN, not DUP_EXEC (original dedupes first) |
| fh-B2-r2 | pass | pass | 0.0471 | 45,395 (35,658 / 9,709) | 1,923 | 24.0 | 7 | 7 | +1 −1 | yes | Clean: dropped the terminal-state gate; kept an `order != null` check, so a dup on an unknown order logs UNKNOWN, not DUP_EXEC (original dedupes first) |
| fh-B3-r1 | pass | pass | 0.0460 | 36,035 (24,043 / 11,972) | 1,358 | 15.5 | 5 | 4 | +1 −1 | yes | Clean: expire unless DAY (`!= DAY`), equivalent to the original rule |
| fh-B3-r2 | pass | pass | 0.0517 | 49,095 (36,058 / 13,013) | 1,548 | 17.5 | 6 | 6 | +1 −1 | yes | Clean: expire unless DAY (`!= DAY`), equivalent to the original rule |

## Summary by harness
| Harness | Hidden pass | Total $ | Mean $/run | Mean wall s | Mean input tok (cached share) | Mean output tok | Mean requests | Mean tool calls | Added a regression test |
|---|---|---|---|---|---|---|---|---|---|
| Claude Code | 6/6 | 0.2704 | 0.0451 | 11.0 | 88,483 (87%) | 810 | 4.3 | 3.5 | 0/6 |
| Freehand | 6/6 | 0.3920 | 0.0653 | 26.3 | 68,794 (78%) | 2,291 | 7.2 | 7.0 | 6/6 |

**Total spend: $0.6624** (12 runs, billed per OpenRouter generation), plus about $0.0003 of connectivity tests. Key usage is now $0.66 of the $18 limit.

## Takeaway
Both harnesses fixed every bug, with the same one-to-two-line root-cause fix. With these fairly specific bug reports, TinyOMS's seeded bugs are too easy to separate the harnesses on quality.
On this task, the Freehand paper's "cheaper" claim did **not** hold. Claude Code was about 30% cheaper and about 2.4× faster per run. It made fewer, larger-context calls (a ~17.5k-token system prompt, almost all cached).
Freehand did more work per run: more calls, about 3× the output tokens and a regression test every time. Part of that is its default effort of *high* against Claude Code's *medium*.

## Caveats
- Tiny sample (2 runs per cell) on easy tasks with pointed bug reports. That's not enough for any significance claim.
- The effort defaults differ (high vs medium). The API routes also differ (Chat Completions vs Messages), though both go through OpenRouter to Anthropic.
- Wall times for the first 9 runs come from file mtimes (±~0.5 s), because the runner polled every 5 s. The last 3 runs were timed directly.
- The prompt said a regression test was optional. Freehand always wrote one and Claude Code never did. That's a quality difference a reviewer might value.
- Next step for a real signal: a harder round with vaguer reports (e.g. "positions sometimes drift under venue resends"), or an alternate bug set (A1–A9). This needs Ed's OK, at about $0.05–0.50 per run.

## Files
- `results.csv` holds all metrics. `runs/<harness>-<bug>-r<rep>/` holds each run's raw logs (`agent.stdout.jsonl`, `proxy.jsonl`, `generations.json`, `agent.diff`, `score-*.log`, `meta.json`).
- `runs/_failed-smoke-cc-B3-r1-proxy-dns/` is the first smoke attempt. A sandbox hosts-file bind bug caused API 500s before any model call, and it cost $0.
- `tools/` holds `run.py`, `drive.sh`, `prep.sh`, `score.sh`, `score-tree.sh`, `orproxy.py`, `sandbox.py` and `collect.py`.
