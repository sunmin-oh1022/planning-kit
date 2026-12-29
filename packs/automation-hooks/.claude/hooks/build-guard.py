#!/usr/bin/env python3
"""PreToolUse(Bash) — 빌드 담당이 아닌 세션의 빌드·빌드 결과 검사 실행을 막는다.

규칙: rules/methodology/parallel-sessions.md
- `.claude/build-owner` 에 담당 세션이 등록돼 있고 그 프로세스가 살아 있을 때만 막는다.
  등록이 없으면 어느 세션이든 빌드한다(혼자 작업하는 날에는 아무 일도 하지 않는다).
- 막는 명령은 `.claude/build-guard.json` 의 `block`(정규식 목록)이 정한다. 파일이 없으면 아래 기본값.
- `allowFlags` 의 표시(기본 `--check`)가 붙은 실행은 결과를 다시 쓰지 않으므로 통과시킨다.
- 읽기·검색·편집은 막지 않는다. 훅 자체가 실패하면 막지 않는다.
"""
import json
import os
import re
import sys

DEFAULT = {
    "block": [
        r"\bbash\s+[^\s;&|]*prototype/build-(all|pdf)\.sh",
        r"\bpython3?\s+(-\S+\s+)*[^\s;&|]*scripts/build-designspec\.py",
    ],
    "allowFlags": ["--check"],
    "queue": "prototype/BUILD-QUEUE.md",
}


def config(root):
    cfg = dict(DEFAULT)
    try:
        with open(os.path.join(root, ".claude", "build-guard.json"), encoding="utf-8") as f:
            data = json.load(f)
        for key in DEFAULT:
            if key in data:
                cfg[key] = data[key]
    except (OSError, ValueError):
        pass
    return cfg


def owner(root):
    try:
        with open(os.path.join(root, ".claude", "build-owner"), encoding="utf-8") as f:
            return dict(line.rstrip("\n").split("=", 1) for line in f if "=" in line)
    except OSError:
        return {}


def alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (ValueError, ProcessLookupError):
        return False
    except PermissionError:
        return True


def main():
    data = json.load(sys.stdin)
    if data.get("tool_name", "Bash") != "Bash":
        return
    cmd = (data.get("tool_input") or {}).get("command") or ""
    root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or "."
    cfg = config(root)
    patterns = [re.compile(p) for p in cfg["block"]]
    hits = [seg for seg in re.split(r"&&|\|\||;|\n", cmd) if any(p.search(seg) for p in patterns)]
    if not hits:
        return
    flags = cfg["allowFlags"]
    if flags and all(any(flag in seg for flag in flags) for seg in hits):
        return
    o = owner(root)
    if not o.get("session") or not alive(o.get("pid", "")):
        return
    if o["session"] == data.get("session_id"):
        return
    sys.stderr.write(
        f"⛔ 차단: 지금 빌드 담당은 다른 세션이다({o.get('host') or o['session']}, 등록 {o.get('claimed_at', '?')}). "
        "이 세션은 원본만 고치고 빌드·빌드 결과 검사는 하지 않는다.\n"
        f"→ 원본 수정을 마치면 `{cfg['queue']}` 끝에 '빌드·확인 필요' 보고를 덧붙이고 멈춘다"
        "(형식: rules/methodology/parallel-sessions.md).\n"
        "→ 담당 세션이 이미 끝난 일이면 사용자에게 확인받은 뒤 `bash scripts/build-owner.sh release --force`.\n"
    )
    sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        pass
