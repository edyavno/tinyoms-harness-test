#!/usr/bin/env python3
"""run.py HARNESS MODEL PROVIDER BUG REP : one sandboxed run under runs/<model-slug>/<harness>-<bug>-r<rep>/

HARNESS: cc (Claude Code), cx (Codex CLI), fhm (Freehand at --effort medium), oc3 (OpenCode, plugin pre-installed).
MODEL: an OpenRouter model id, e.g. anthropic/claude-sonnet-5.5, anthropic/claude-opus-5.5, openai/gpt-6.3-astra.
PROVIDER: the OpenRouter provider every request is pinned to (anthropic or openai), no fallbacks.
Needs OPENROUTER_API_KEY in the environment. The key is passed to the agent only through env, never argv, and is
scrubbed from the run folder afterwards. Optional HARD_STOP_USAGE: stop the run if the key's usage reaches it.

This is the per-round runner used for the experiment (run.py / run_opus.py / run_astra.py), merged into one file with
the box-specific paths replaced by repo-relative ones.
"""
import json, os, signal, subprocess, sys, time, urllib.request
TOOLS = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); import sandbox
H, MODEL, PIN_PROVIDER, BUG, REP = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
assert H in ("cc", "cx", "fhm", "oc3"), H
RUN = os.path.join(os.environ.get("RUNS_DIR") or os.path.join(ROOT, "runs"), MODEL.split("/")[-1], f"{H}-{BUG}-r{REP}")
PROMPTS = os.path.join(ROOT, "reports"); PER_RUN_USD = 1.50; TIMEOUT_S = 20 * 60
PORT = 18700 + {"cc": 0, "fhm": 2, "oc3": 5, "cx": 6}[H] * 20 + {"B1": 0, "B2": 1, "B3": 2, "A1": 3, "A2": 4, "A5": 5}[BUG] * 3 + REP
PROXY_HOST = "openrouter.ai.proxy.local"
KEY = os.environ["OPENROUTER_API_KEY"]

def key_usage():
    req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {KEY}"})
    return json.load(urllib.request.urlopen(req, timeout=30))["data"]["usage"]

def proxy_cost(path):
    c = 0.0
    if os.path.exists(path):
        for line in open(path):
            try: c += float(((json.loads(line).get("usage") or {}).get("cost")) or 0)
            except Exception: pass
    return c

os.makedirs(os.path.dirname(RUN), exist_ok=True)
if os.path.exists(RUN): sys.exit(f"{RUN} exists; refusing to overwrite")
subprocess.run(["bash", f"{TOOLS}/prep.sh", BUG, RUN], check=True)
open(f"{RUN}/hosts", "w").write(f"127.0.0.1 localhost\n127.0.0.1 {PROXY_HOST}\n")
if H == "oc3":  # block npm registries so a per-run plugin install can't happen silently
    open(f"{RUN}/hosts", "a").write("0.0.0.0 registry.npmjs.org\n0.0.0.0 registry.yarnpkg.com\n0.0.0.0 registry.npmmirror.com\n")
task = open(f"{PROMPTS}/task-{BUG}.txt").read(); open(f"{RUN}/prompt.txt", "w").write(task)
plog = f"{RUN}/proxy.jsonl"
proxy = subprocess.Popen([sys.executable, f"{TOOLS}/orproxy.py", str(PORT), plog, PIN_PROVIDER], stdout=open(f"{RUN}/proxy.out", "w"), stderr=subprocess.STDOUT)
time.sleep(1.0)
env = sandbox.base_env(); base = f"http://{PROXY_HOST}:{PORT}/api"
if H == "cc":  # Claude Code through OpenRouter's Anthropic-compatible endpoint
    env.update({"ANTHROPIC_BASE_URL": base, "ANTHROPIC_AUTH_TOKEN": KEY, "ANTHROPIC_API_KEY": "",
                "ANTHROPIC_MODEL": MODEL, "ANTHROPIC_DEFAULT_SONNET_MODEL": MODEL, "ANTHROPIC_DEFAULT_OPUS_MODEL": MODEL,
                "ANTHROPIC_DEFAULT_HAIKU_MODEL": MODEL, "ANTHROPIC_SMALL_FAST_MODEL": MODEL,
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1",
                "DISABLE_ERROR_REPORTING": "1"})
    # The Sonnet round ran without --effort (Claude Code's default there is medium); the Opus round set it explicitly.
    inner = ["claude", "-p", task, "--model", MODEL, "--output-format", "stream-json", "--verbose",
             "--dangerously-skip-permissions", "--max-budget-usd", str(PER_RUN_USD), "--effort", "medium"]
elif H == "cx":  # Codex CLI via OpenRouter as a custom provider (Responses API), effort medium in config.toml
    chome = f"{RUN}/home/.codex"; os.makedirs(chome, exist_ok=True)
    open(f"{chome}/config.toml", "w").write(
        f'model = "{MODEL}"\nmodel_provider = "openrouter"\nmodel_reasoning_effort = "medium"\n'
        'approval_policy = "never"\nsandbox_mode = "danger-full-access"\ncheck_for_update_on_startup = false\n\n'
        '[model_providers.openrouter]\nname = "OpenRouter"\n'
        f'base_url = "{base}/v1"\nenv_key = "OPENROUTER_API_KEY"\nwire_api = "responses"\n')
    env.update({"OPENROUTER_API_KEY": KEY, "CODEX_HOME": "/home/agent/.codex"})
    # Codex's own sandbox is bypassed; the bubblewrap sandbox is the boundary, as for the other harnesses.
    inner = ["codex", "exec", "--json", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox", task]
elif H == "oc3":  # OpenCode with its @opencode-ai/plugin package pre-installed (see README: the startup-install stall)
    ocfg = f"{RUN}/home/.config/opencode"; os.makedirs(ocfg, exist_ok=True)
    tmpl = os.environ.get("OC_TEMPLATE") or f"{TOOLS}/opencode-plugin-template"
    if not os.path.isdir(f"{tmpl}/node_modules"): sys.exit(f"{tmpl}/node_modules missing; run scripts/setup.sh first")
    subprocess.run(["cp", "-r", f"{tmpl}/.", ocfg], check=True)
    subprocess.run(["chmod", "-R", "u+w", ocfg], check=True)
    prov = {"options": {"baseURL": base + "/v1", "apiKey": "{env:OPENROUTER_API_KEY}"}}
    if MODEL.startswith("openai/gpt-6.3-astra"):  # not in OpenCode 1.19.6's bundled model list (models fetch is disabled), so declare it
        prov["models"] = {MODEL: {"name": "GPT-6.3 Astra", "reasoning": True, "tool_call": True, "limit": {"context": 400000, "output": 128000}}}
    json.dump({"$schema": "https://opencode.ai/config.json", "autoupdate": False, "share": "disabled",
               "provider": {"openrouter": prov}}, open(f"{ocfg}/opencode.json", "w"), indent=1)
    env.update({"OPENROUTER_API_KEY": KEY, "OPENCODE_DISABLE_AUTOUPDATE": "1", "OPENCODE_DISABLE_MODELS_FETCH": "1"})
    inner = ["opencode", "run", "--pure", "--auto", "--format", "json", "--variant", "medium", "-m", "openrouter/" + MODEL, task]
else:  # fhm: Freehand over Chat Completions, effort medium
    fhome = f"{RUN}/home/.freehand"; os.makedirs(fhome, exist_ok=True)
    json.dump({"provider": "openai-chat", "model": MODEL, "api_base": base + "/v1", "api_key_env": "OPENROUTER_API_KEY",
               "auth": "api_key", "session_titles": "off"}, open(f"{fhome}/config.json", "w"), indent=1)
    env.update({"OPENROUTER_API_KEY": KEY, "FREEHAND_HOME": "/home/agent/.freehand"})
    inner = ["freehand", "-p", task, "--json", "--effort", "medium"]
argv = sandbox.bwrap_argv(RUN, inner)
i = argv.index("--chdir"); argv = argv[:i] + ["--ro-bind", f"{RUN}/hosts", "/etc/hosts"] + argv[i:]
u0 = key_usage(); t0 = time.time(); killed = None
out = open(f"{RUN}/agent.stdout.jsonl", "w"); err = open(f"{RUN}/agent.stderr.log", "w")
p = subprocess.Popen(argv, env=env, stdout=out, stderr=err, start_new_session=True)
last_key_check = 0
while p.poll() is None:
    time.sleep(0.5)
    el = time.time() - t0
    if el > TIMEOUT_S: killed = "timeout"
    elif proxy_cost(plog) > PER_RUN_USD: killed = "budget(proxy)"
    elif os.environ.get("HARD_STOP_USAGE") and u0 + proxy_cost(plog) >= float(os.environ["HARD_STOP_USAGE"]): killed = "hard-stop(global)"
    elif el - last_key_check > 60:
        last_key_check = el
        try:
            if key_usage() - u0 > PER_RUN_USD + 0.10: killed = "budget(key)"
        except Exception: pass
    if killed:
        os.killpg(p.pid, signal.SIGTERM); time.sleep(5)
        try: os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        break
rc = p.wait(); wall = time.time() - t0
out.close(); err.close()
time.sleep(3); proxy.terminate()
time.sleep(20); u1 = key_usage()
score = subprocess.run(["bash", f"{TOOLS}/score.sh", BUG, RUN], capture_output=True, text=True).stdout.strip()
meta = {"harness": H, "bug": BUG, "rep": REP, "model": MODEL, "exit_code": rc, "killed": killed, "wall_s": round(wall, 1), "t0": t0,
        "key_usage_before": u0, "key_usage_after": u1, "key_delta_usd": round(u1 - u0, 6),
        "proxy_cost_usd": round(proxy_cost(plog), 6), "score": json.loads(score.splitlines()[-1]) if score else None}
# scrub: make sure the key never landed in any file of the run folder
hits = 0
for d, _, fs in os.walk(RUN):
    for name in fs:
        f = os.path.join(d, name)
        if os.path.islink(f): continue
        try: data = open(f, "rb").read()
        except OSError: continue
        if KEY.encode() in data:
            open(f, "wb").write(data.replace(KEY.encode(), b"[REDACTED]")); hits += 1
meta["scrubbed_files"] = hits; json.dump(meta, open(f"{RUN}/meta.json", "w"), indent=1)
print(json.dumps(meta))
