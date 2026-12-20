"""shift: pick a path, check Termux prerequisites, clone or install an option."""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from typing import Dict, List, Optional

from . import __version__

OPTIONS: Dict[str, dict] = {
    "mcp": {
        "repo": "shift-mcp",
        "title": "Option 1: standalone Termux MCP server",
        "summary": "A zero-dependency MCP server that runs inside Termux (stdio or Streamable HTTP) with a default-deny policy.",
        "command": "shift-mcp",
    },
    "connect": {
        "repo": "shift-connect",
        "title": "Option 2: connect your phone as a remote MCP now",
        "summary": "Opens a Cloudflare quick tunnel (or Tailscale Funnel) to a local Streamable HTTP MCP server and prints client configs.",
        "command": "shift-connect",
    },
    "live": {
        "repo": "shift-live",
        "title": "Option 3: always-on live MCP on your phone",
        "summary": "Supervises shift-mcp and the tunnel, restarts them with backoff, writes status, and can autostart with Termux:Boot.",
        "command": "shift-live",
    },
    "bridge": {
        "repo": "shift-bridge",
        "title": "Option 4: expose the existing Super phone bridge as MCP",
        "summary": "An MCP adapter (stdio or Streamable HTTP) that forwards to the Super phone bridge on 127.0.0.1:8765.",
        "command": "shift-bridge",
    },
}
ALIASES = {"1": "mcp", "2": "connect", "3": "live", "4": "bridge"}
GITHUB = "https://github.com/fitzyracing1/"


def repo_url(name: str) -> str:
    return GITHUB + OPTIONS[name]["repo"] + ".git"


def resolve_option(value: str) -> str:
    v = value.strip().lower()
    v = ALIASES.get(v, v)
    if v.startswith("shift-"):
        v = v[len("shift-"):]
    if v not in OPTIONS:
        raise ValueError("unknown option %r (choose mcp, connect, live, bridge or 1-4)" % value)
    return v


def is_termux() -> bool:
    return "com.termux" in os.environ.get("PREFIX", "") or os.path.isdir("/data/data/com.termux/files/usr")


def check_prereqs() -> dict:
    tools = {}
    for name in ("python", "python3", "pip", "git", "cloudflared", "ssh", "termux-battery-status", "shift-mcp",
                 "shift-connect", "shift-live", "shift-bridge"):
        tools[name] = shutil.which(name)
    py_ok = sys.version_info >= (3, 9)
    notes: List[str] = []
    if not is_termux():
        notes.append("Not running inside Termux. These tools are meant for Termux on Android, but also run on Linux.")
    if not (tools["python"] or tools["python3"]):
        notes.append("Python missing. In Termux: pkg install python")
    if not py_ok:
        notes.append("Python 3.9 or newer is required.")
    if not tools["git"]:
        notes.append("git missing. In Termux: pkg install git")
    if not tools["termux-battery-status"]:
        notes.append("Termux:API commands missing. Install the Termux:API app from F-Droid and run: pkg install termux-api")
    if not tools["cloudflared"]:
        notes.append("cloudflared missing (only needed for tunnels). In Termux: pkg install cloudflared")
    return {
        "termux": is_termux(),
        "python": sys.version.split()[0],
        "python_ok": py_ok,
        "platform": platform.platform(),
        "tools": {k: bool(v) for k, v in tools.items()},
        "notes": notes,
    }


def install_commands(name: str, method: str = "pip") -> List[List[str]]:
    url = "git+" + repo_url(name)
    if method == "pip":
        return [[sys.executable, "-m", "pip", "install", url]]
    if method == "clone":
        return [["git", "clone", repo_url(name)]]
    raise ValueError("method must be pip or clone")


def format_options() -> str:
    lines = ["Shift: four ways to use your Termux phone through MCP", ""]
    for i, (key, o) in enumerate(OPTIONS.items(), 1):
        lines.append("%d. %-8s %s" % (i, key, o["title"]))
        lines.append("   %s" % o["summary"])
        lines.append("   %s%s" % (GITHUB, o["repo"]))
        lines.append("")
    lines.append("Pick one with:  shift install <mcp|connect|live|bridge>   (add --dry-run to only print the commands)")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="shift", description="Landing helper for the Shift Termux MCP repos.")
    p.add_argument("--version", action="version", version="shift " + __version__)
    sub = p.add_subparsers(dest="command")
    ls = sub.add_parser("list", help="list the four options")
    ls.add_argument("--json", action="store_true")
    ck = sub.add_parser("check", help="check Termux prerequisites")
    ck.add_argument("--json", action="store_true")
    ins = sub.add_parser("install", help="install one option (pip from GitHub) or clone it")
    ins.add_argument("option", help="mcp, connect, live, bridge, or 1-4")
    ins.add_argument("--method", choices=["pip", "clone"], default="pip")
    ins.add_argument("--dir", help="directory to clone into (clone method)")
    ins.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in (None, "list"):
        if getattr(args, "json", False):
            print(json.dumps({k: dict(v, url=GITHUB + v["repo"]) for k, v in OPTIONS.items()}, indent=2))
        else:
            print(format_options())
        return 0
    if args.command == "check":
        rep = check_prereqs()
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            print("Termux: %s | Python %s" % ("yes" if rep["termux"] else "no", rep["python"]))
            for k, v in rep["tools"].items():
                print("  [%s] %s" % ("x" if v else " ", k))
            for n in rep["notes"]:
                print("  note: %s" % n)
        return 0 if rep["python_ok"] else 1
    if args.command == "install":
        try:
            name = resolve_option(args.option)
        except ValueError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2
        cmds = install_commands(name, args.method)
        for c in cmds:
            print("+", " ".join(c))
        if args.dry_run:
            return 0
        for c in cmds:
            rc = subprocess.call(c, cwd=args.dir if args.method == "clone" else None)
            if rc != 0:
                return rc
        print("Installed %s. Try: %s --help" % (OPTIONS[name]["repo"], OPTIONS[name]["command"]))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
