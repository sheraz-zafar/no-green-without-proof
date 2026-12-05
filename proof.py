#!/usr/bin/env python3
"""Capture a small JSON receipt for a command you trust."""
import argparse
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import time

VERSION = 1


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def git(*args):
    try:
        return subprocess.run(
            ["git", *args], check=True, text=True, encoding="utf-8",
            errors="replace", stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def state():
    head = git("rev-parse", "--verify", "HEAD")
    status = git("status", "--porcelain", "--untracked-files=normal")
    return {"head": head, "clean": None if status is None else not bool(status)}


def run(args):
    cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not cmd:
        print("proof: a command is required after --", file=sys.stderr)
        return 2
    if args.timeout is not None and args.timeout <= 0:
        print("proof: timeout must be positive", file=sys.stderr)
        return 2
    before, started, tick = state(), utc(), time.monotonic()
    outcome = "exited"
    try:
        code = subprocess.run(cmd, timeout=args.timeout).returncode
        code = 128 - code if code < 0 else code
    except subprocess.TimeoutExpired:
        code, outcome = 124, "timeout"
    except OSError:
        code, outcome = 127, "not_started"
    except KeyboardInterrupt:
        code, outcome = 130, "interrupted"
    duration = round(time.monotonic() - tick, 3)
    finished, after = utc(), state()
    data = {
        "schema": VERSION, "label": args.label,
        "argv": None if args.omit_argv else cmd,
        "exit_code": code, "outcome": outcome, "started_at": started,
        "finished_at": finished, "duration_s": duration,
        "before": before, "after": after,
    }
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation avoids silently replacing an earlier receipt.
        with args.output.open("x", encoding="utf-8") as fp:
            json.dump(data, fp, ensure_ascii=False, indent=2)
            fp.write("\n")
    except OSError as exc:
        print(f"proof: could not write receipt: {exc}", file=sys.stderr)
        return code or 2
    print(f"proof: {args.label}: {outcome}, exit {code} ({args.output})", file=sys.stderr)
    return code


def check(args):
    try:
        with args.receipt.open(encoding="utf-8") as fp:
            data = json.load(fp)
        if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != VERSION:
            raise ValueError("unsupported receipt schema")
        if type(data.get("exit_code")) is not int or data["exit_code"] != 0 or data.get("outcome") != "exited":
            raise ValueError("the recorded command did not pass")
        before, after = data.get("before"), data.get("after")
        if not isinstance(before, dict) or not isinstance(after, dict):
            raise ValueError("missing Git state")
        current = state() if args.require_head or args.require_clean else {}
        if args.require_head:
            head = current.get("head")
            if not head or before.get("head") != head or after.get("head") != head:
                raise ValueError("receipt is not for the current Git commit")
        if args.require_clean and any(s.get("clean") is not True for s in (before, after, current)):
            raise ValueError("receipt or current working tree is not clean")
    except (OSError, ValueError, UnicodeError) as exc:
        print(f"proof: {exc}", file=sys.stderr)
        return 1
    print("proof: receipt passes the requested checks")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    r = sub.add_parser("run")
    r.add_argument("--label", required=True)
    r.add_argument("--output", type=Path, required=True)
    r.add_argument("--timeout", type=int, metavar="SECONDS")
    r.add_argument("--omit-argv", action="store_true", help="do not store command arguments")
    r.add_argument("command", nargs=argparse.REMAINDER)
    c = sub.add_parser("check")
    c.add_argument("receipt", type=Path)
    c.add_argument("--require-head", action="store_true")
    c.add_argument("--require-clean", action="store_true")
    args = parser.parse_args()
    return run(args) if args.action == "run" else check(args)


if __name__ == "__main__":
    raise SystemExit(main())
