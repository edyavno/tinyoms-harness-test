"""Build the bubblewrap argv and a clean env for one run. The key goes only into env (never argv).
HARNESS_ENV is a directory holding the toolchain (jdk/, maven/, fh-venv/, claude/, opencode/, codex/). It is bound
read-only at /opt/harness inside the sandbox."""
import os
HARNESS_ENV = os.environ.get("HARNESS_ENV") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".work", "harness-env")
def bwrap_argv(run, inner):
    return ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
            "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/sbin", "/sbin", "--ro-bind", "/etc", "/etc",
            "--ro-bind", os.path.abspath(HARNESS_ENV), "/opt/harness", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--bind", f"{run}/work", "/work", "--bind", f"{run}/home", "/home/agent",
            "--unshare-all", "--share-net", "--die-with-parent", "--new-session", "--chdir", "/work/tinyoms"] + inner
def base_env():
    return {"PATH": "/opt/harness/jdk/bin:/opt/harness/maven/bin:/opt/harness/fh-venv/bin:/opt/harness/claude/node_modules/.bin:/opt/harness/opencode/node_modules/.bin:/opt/harness/codex/node_modules/.bin:/usr/local/bin:/usr/bin:/bin",
            "HOME": "/home/agent", "USER": "agent", "LANG": "C.UTF-8", "TERM": "dumb",
            "JAVA_HOME": "/opt/harness/jdk", "TMPDIR": "/tmp", "MAVEN_OPTS": "-Duser.home=/home/agent"}
