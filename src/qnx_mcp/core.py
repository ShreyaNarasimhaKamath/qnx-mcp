"""Core helpers: SDP discovery, qcc builds, and ssh/scp to a QNX 8.0 target.

Standard library only, so it can be tested without the MCP SDK or QNX installed.
Every function returns a plain dict: {"ok": bool, ...} so an agent can read it.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

# qcc "-V" variants for QNX 8.0 targets
ARCH_VARIANTS = {"x86_64": "gcc_ntox86_64", "aarch64": "gcc_ntoaarch64le"}
MAX_OUTPUT = 20_000
_SAFE_LIB = re.compile(r"^[A-Za-z0-9_+.-]+$")
_SAFE_REMOTE = re.compile(r"^[A-Za-z0-9_./-]+$")


# ---------------------------------------------------------------- workspace
def workspace() -> Path:
    """Directory the agent may read/write. Set QNX_MCP_WORKSPACE to change it."""
    base = Path(os.environ.get("QNX_MCP_WORKSPACE", Path.cwd() / "workspace")).resolve()
    base.mkdir(parents=True, exist_ok=True)
    return base


def safe_path(rel: str | os.PathLike) -> Path:
    """Resolve rel inside the workspace; refuse anything that escapes it."""
    base = workspace()
    p = (base / rel).resolve()
    if p != base and base not in p.parents:
        raise ValueError(f"path escapes workspace: {rel}")
    return p


# ---------------------------------------------------------------- SDP / qcc
def find_sdp_root() -> Optional[Path]:
    cands: list[Path] = []
    if os.environ.get("QNX_SDP_ROOT"):
        cands.append(Path(os.environ["QNX_SDP_ROOT"]))
    if os.environ.get("QNX_HOST"):
        try:
            cands.append(Path(os.environ["QNX_HOST"]).parents[2])
        except IndexError:
            pass
    cands += [Path("C:/qnx800"), Path.home() / "qnx800"]
    for c in cands:
        if (c / "host").is_dir() and (c / "target").is_dir():
            return c
    return None


def _first_dir(paths: Iterable[Path]) -> Optional[Path]:
    for p in paths:
        if p.is_dir():
            return p
    return None


def sdp_env(root: Path) -> dict:
    """Environment equivalent to sourcing qnxsdp-env for this SDP install."""
    if sys.platform.startswith("win"):
        prefs = ["win64", "win"]
    elif sys.platform == "darwin":
        prefs = ["darwin", "macos"]
    else:
        prefs = ["linux", "linux64"]
    host = _first_dir([root / "host" / p / "x86_64" for p in prefs])
    target = _first_dir(sorted((root / "target").glob("qnx*")))
    if host is None or target is None:
        raise RuntimeError(f"no host/target dirs under {root}")
    env = dict(os.environ)
    env["QNX_HOST"] = str(host)
    env["QNX_TARGET"] = str(target)
    env["PATH"] = os.pathsep.join([str(host / "usr" / "bin"), env.get("PATH", "")])
    env["MAKEFLAGS"] = f"-I{target}/usr/include"
    return env


def build_command(qcc: str, sources: list, output, arch: str = "x86_64",
                  libs: Iterable[str] = (), debug: bool = True) -> list:
    if arch not in ARCH_VARIANTS:
        raise ValueError(f"arch must be one of {sorted(ARCH_VARIANTS)}")
    cmd = [qcc, f"-V{ARCH_VARIANTS[arch]}", "-Wall"]
    if debug:
        cmd.append("-g")
    cmd += ["-o", str(output)] + [str(s) for s in sources]
    for lib in libs:
        if not _SAFE_LIB.match(lib):
            raise ValueError(f"bad library name: {lib}")
        cmd.append(f"-l{lib}")
    return cmd


# ---------------------------------------------------------------- running
def _clip(text: str) -> str:
    return text if len(text) <= MAX_OUTPUT else text[:MAX_OUTPUT] + "\n...[truncated]"


def _run(cmd: list, env: Optional[dict] = None, cwd=None, timeout: int = 60) -> dict:
    shown = " ".join(str(c) for c in cmd)
    try:
        p = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True,
                           errors="replace", timeout=timeout)
        return {"ok": p.returncode == 0, "returncode": p.returncode,
                "stdout": _clip(p.stdout), "stderr": _clip(p.stderr), "cmd": shown}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"timed out after {timeout}s", "cmd": shown}
    except FileNotFoundError as e:
        return {"ok": False, "error": f"program not found: {e}", "cmd": shown}


# ---------------------------------------------------------------- target
def to_wsl_path(path: str) -> str:
    """C:\\dir\\f -> /mnt/c/dir/f (for handing Windows paths to tools running inside WSL)."""
    p = str(path).replace("\\", "/")
    if len(p) > 2 and p[1] == ":" and p[0].isalpha():
        return f"/mnt/{p[0].lower()}{p[2:]}"
    return p


@dataclass
class Target:
    host: str = "127.0.0.1"
    port: int = 22
    user: str = "qnxuser"
    key: Optional[str] = None
    via_wsl: bool = False  # run ssh/scp inside WSL (VM network is only reachable from there)

    @classmethod
    def from_env(cls) -> "Target":
        return cls(
            host=os.environ.get("QNX_TARGET_HOST", "127.0.0.1"),
            port=int(os.environ.get("QNX_TARGET_PORT", "22")),
            user=os.environ.get("QNX_TARGET_USER", "qnxuser"),
            key=os.environ.get("QNX_SSH_KEY") or None,
            via_wsl=os.environ.get("QNX_SSH_VIA_WSL", "").lower() in ("1", "true", "yes"),
        )

    def _opts(self) -> list:
        # known-hosts file path is interpreted by the ssh that actually runs
        on_windows = sys.platform.startswith("win") and not self.via_wsl
        null = "NUL" if on_windows else "/dev/null"
        opts = ["-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
                "-o", f"UserKnownHostsFile={null}", "-o", "ConnectTimeout=10"]
        if self.key:
            opts += ["-i", self.key]
        return opts

    def _prefix(self) -> list:
        return ["wsl.exe", "--exec"] if self.via_wsl else []

    def ssh_cmd(self, remote: str) -> list:
        exe = "/usr/bin/ssh" if self.via_wsl else "ssh"
        return [*self._prefix(), exe, "-p", str(self.port), *self._opts(),
                f"{self.user}@{self.host}", remote]

    def scp_cmd(self, local: str, remote_path: str) -> list:
        exe = "/usr/bin/scp" if self.via_wsl else "scp"
        src = to_wsl_path(local) if self.via_wsl else local
        return [*self._prefix(), exe, "-P", str(self.port), *self._opts(), src,
                f"{self.user}@{self.host}:{remote_path}"]


# ---------------------------------------------------------------- operations
def check_env() -> dict:
    root = find_sdp_root()
    info: dict = {"sdp_root": str(root) if root else None,
                  "workspace": str(workspace()),
                  "ssh": bool(shutil.which("wsl" if Target.from_env().via_wsl else "ssh"))}
    if root is None:
        info.update(ok=False, hint="Set QNX_SDP_ROOT to your QNX SDP 8.0 install (e.g. C:/qnx800)")
        return info
    env = sdp_env(root)
    qcc = shutil.which("qcc", path=env["PATH"])
    info["qcc"] = qcc
    cfg = vars(Target.from_env()).copy()
    cfg["key"] = bool(cfg["key"])
    info["target_cfg"] = cfg
    reach = _run(Target.from_env().ssh_cmd("uname -a"), timeout=15)
    info["target_reachable"] = reach["ok"]
    info["target_uname"] = reach.get("stdout", "").strip()
    if not reach["ok"]:
        info["target_error"] = reach.get("stderr") or reach.get("error")
    info["ok"] = bool(qcc)
    return info


def build(sources: list, output: Optional[str] = None, arch: str = "x86_64",
          libs: Iterable[str] = ()) -> dict:
    root = find_sdp_root()
    if root is None:
        return {"ok": False, "error": "QNX SDP not found; set QNX_SDP_ROOT"}
    env = sdp_env(root)
    qcc = shutil.which("qcc", path=env["PATH"])
    if not qcc:
        return {"ok": False, "error": "qcc not found in SDP host tools (license active?)"}
    srcs = [safe_path(s) for s in sources]
    missing = [str(s) for s in srcs if not s.exists()]
    if missing:
        return {"ok": False, "error": f"missing source files: {missing}"}
    out = safe_path(output) if output else safe_path(f"bin/{srcs[0].stem}-{arch}")
    out.parent.mkdir(parents=True, exist_ok=True)
    res = _run(build_command(qcc, srcs, out, arch, libs), env=env, cwd=workspace(), timeout=120)
    res["output"] = str(out) if res["ok"] else None
    return res


def deploy(local: str, remote_dir: str = "/tmp") -> dict:
    src = safe_path(local)
    if not src.is_file():
        return {"ok": False, "error": f"not a file: {src}"}
    if not _SAFE_REMOTE.match(remote_dir):
        return {"ok": False, "error": "remote_dir has unsafe characters"}
    t = Target.from_env()
    res = _run(t.scp_cmd(str(src), f"{remote_dir}/{src.name}"), timeout=60)
    if res["ok"]:
        chmod = _run(t.ssh_cmd(f"chmod +x {remote_dir}/{src.name}"), timeout=15)
        res["remote_path"] = f"{remote_dir}/{src.name}"
        res["chmod_ok"] = chmod["ok"]
    return res


def remote_command(command: str, sudo: bool = False) -> str:
    """Optionally prefix with passwordless sudo (-n: never prompt, fail instead)."""
    return f"sudo -n {command}" if sudo else command


def run_on_target(command: str, timeout: int = 30, sudo: bool = False) -> dict:
    """Run a shell command on the QNX target (a sandbox VM by design).

    sudo=True runs it as root via `sudo -n`, needed e.g. to register paths under /dev.
    """
    return _run(Target.from_env().ssh_cmd(remote_command(command, sudo)),
                timeout=min(max(timeout, 1), 120))


# pidin as a normal user hides root-owned processes; try sudo first, fall back to plain.
DIAG_COMMANDS = {
    "system": "pidin info",
    "processes": "sudo -n pidin 2>/dev/null || pidin",
    "memory": "sudo -n pidin mem 2>/dev/null || pidin mem",
}


def diagnostics() -> dict:
    t = Target.from_env()
    return {name: _run(t.ssh_cmd(cmd), timeout=20) for name, cmd in DIAG_COMMANDS.items()}


def logs(lines: int = 50) -> dict:
    res = _run(Target.from_env().ssh_cmd("sloginfo"), timeout=20)
    if res.get("ok"):
        res["stdout"] = "\n".join(res["stdout"].splitlines()[-max(1, lines):])
    return res


def write_file(path: str, content: str) -> dict:
    p = safe_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8", newline="\n")
    return {"ok": True, "path": str(p), "bytes": len(content.encode())}


def list_workspace() -> dict:
    base = workspace()
    return {"ok": True, "workspace": str(base),
            "files": sorted(str(p.relative_to(base)).replace("\\", "/")
                            for p in base.rglob("*") if p.is_file())}
