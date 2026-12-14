#!/usr/bin/env python3
"""collect.py RUNS_DIR OUT.csv : aggregate RUNS_DIR/<harness>-<bug>-r<rep>/ into a results CSV.
Costs and provider are checked per generation through OpenRouter's /generation API (the billed figure), so it needs
OPENROUTER_API_KEY unless each run already has generations.json."""
import csv, glob, json, os, sys, time, urllib.request
RUNS, OUTCSV = sys.argv[1], sys.argv[2]; KEY = os.environ.get("OPENROUTER_API_KEY", "")
FH = os.environ.get("FREEHAND_REF", "67dfee3")
VERS = {"cc": "Claude Code 2.1.337", "fhm": f"Freehand 0.1.3 @ {FH} (effort medium)", "oc3": "OpenCode 1.19.6 (variant medium) oc3 plugin pre-installed", "cx": "Codex CLI 0.177.4"}
EFFORT = {"cc": "medium", "fhm": "medium (set)", "oc3": "medium (--variant medium)", "cx": "medium (model_reasoning_effort)"}
def gen(g):
    for _ in range(5):
        try:
            req = urllib.request.Request(f"https://openrouter.ai/api/v1/generation?id={g}", headers={"Authorization": f"Bearer {KEY}"})
            return json.load(urllib.request.urlopen(req, timeout=30))["data"]
        except Exception:
            time.sleep(3)
    return None
rows = []
for run in sorted(glob.glob(f"{RUNS}/*-[AB][0-9]-r*")):
    m = json.load(open(f"{run}/meta.json")); H = m["harness"]
    reqs = [json.loads(l) for l in open(f"{run}/proxy.jsonl")] if os.path.exists(f"{run}/proxy.jsonl") else []
    reqs = [r for r in reqs if r.get("usage")]  # drops OpenCode's failed title-model probe (404, no usage, $0)
    inp = cached = cwrite = out = 0; cost_proxy = 0.0
    for r in reqs:
        u = r.get("usage") or {}; cost_proxy += float(u.get("cost") or 0)
        if "input_tokens" in u and "input_tokens_details" in u:  # OpenAI Responses shape (input_tokens includes cached)
            d = u.get("input_tokens_details") or {}
            inp += u.get("input_tokens") or 0; cached += d.get("cached_tokens") or 0; cwrite += d.get("cache_write_tokens") or 0
            out += u.get("output_tokens") or 0
        elif "input_tokens" in u:   # Anthropic Messages shape
            cr, cw = u.get("cache_read_input_tokens") or 0, u.get("cache_creation_input_tokens") or 0
            inp += (u.get("input_tokens") or 0) + cr + cw; cached += cr; cwrite += cw; out += u.get("output_tokens") or 0
        elif "prompt_tokens" in u:  # Chat Completions shape (prompt_tokens includes cached)
            d = u.get("prompt_tokens_details") or {}
            inp += u.get("prompt_tokens") or 0; cached += d.get("cached_tokens") or 0; cwrite += d.get("cache_write_tokens") or 0
            out += u.get("completion_tokens") or 0
    gp = os.path.join(run, "generations.json")
    if os.path.exists(gp): gens = json.load(open(gp))
    else:
        gens = [gen(r["gen"]) for r in reqs if r.get("gen")]
        gens = [{k: g.get(k) for k in ("id", "provider_name", "model", "total_cost")} for g in gens if g]
        json.dump(gens, open(gp, "w"), indent=1)
    billed = sum(float(g.get("total_cost") or 0) for g in gens)
    providers = sorted({g.get("provider_name") or "?" for g in gens})
    tools = turns = 0
    for l in open(f"{run}/agent.stdout.jsonl").read().splitlines():
        try: e = json.loads(l)
        except Exception: continue
        if H == "cc":
            if e.get("type") == "assistant":
                tools += sum(1 for c in (e.get("message") or {}).get("content", []) if c.get("type") == "tool_use")
            if e.get("type") == "result": turns = e.get("num_turns") or turns
        elif H == "cx":
            if e.get("type") == "item.completed" and (e.get("item") or {}).get("type") in ("command_execution", "file_change", "mcp_tool_call", "web_search"): tools += 1
            if e.get("type") == "turn.completed": turns += 1
        elif H == "oc3":
            if e.get("type") == "tool_use": tools += 1
            if e.get("type") == "step_finish": turns += 1
        else:  # fhm
            if e.get("type") == "tool_start": tools += 1
            if e.get("type") == "model_call": turns += 1
    add = dele = 0
    for l in open(f"{run}/diff-main-numstat.txt"):
        a, d, _ = l.split("\t", 2); add += int(a); dele += int(d)
    changed = [l.strip() for l in open(f"{run}/changed-files.txt") if l.strip()]
    s = m["score"]
    rows.append({"run": os.path.basename(run), "harness": VERS[H], "model": m["model"], "providers": "/".join(providers),
                 "bug": m["bug"], "rep": m["rep"], "effort": EFFORT[H], "hidden_pass": s["hidden_rc"] == 0, "public_pass": s["public_rc"] == 0,
                 "other_hidden": s["other_hidden"], "agent_tests_pass": s["agent_suite_rc"] == 0,
                 "cost_usd": round(billed, 4), "cost_proxy_usd": round(cost_proxy, 4),
                 "input_tokens": inp, "cached_read_tokens": cached, "cache_write_tokens": cwrite, "output_tokens": out,
                 "wall_s": m["wall_s"], "wall_note": "timed", "model_requests": len(reqs), "turns": turns, "tool_calls": tools,
                 "main_lines_added": add, "main_lines_deleted": dele, "files_changed": len(changed),
                 "test_files_changed": sum(1 for c in changed if "/test/" in c), "killed": m["killed"] or "", "exit_code": m["exit_code"]})
with open(OUTCSV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"{len(rows)} runs -> {OUTCSV}")
