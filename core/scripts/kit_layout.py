#!/usr/bin/env python3
"""kit_layout.py — 프로젝트 구조 선언(.planning/kit.json 의 layout)을 읽는다.

왜 있나: 킷 도구는 한 가지 구조만 알았다 — ID 는 종류가 앞(`REQ-STR-0001`), 도메인 문서는
`docs/domains/{도메인}/`. 도메인이 앞에 오는 프로젝트(`STR-REQ-001`, `docs/STR/`)는 검사·인덱스·
기준서 수치가 전부 틀렸고, 프로젝트가 킷 스크립트를 직접 고쳐 버텼다. 구조를 **선언**하면
킷 도구와 Releasekit Studio 가 같은 선언을 읽는다(rules/methodology/indexing.md §1.5).

계약 v1 — Studio 와 공유한다. 바꾸려면 version 을 올린다.

    "layout": {
      "version": 1,                                   # 필수. 지금은 1 만
      "id": { "order": "domain-first" },              # 필수. type-first | domain-first
      "domains": { "root": "docs/{DOMAIN}",           # 선택. {domain}(소문자 폴더)·{DOMAIN}(대문자 폴더)을 한 칸으로 정확히 한 번
                   "codes": ["STR", "KYC"] },         # 선택. 비우면 폴더에서 찾는다
      "prototypeRoots": ["mocks/"],                   # 선택. 화면설계 폴더
      "referenceOnly": ["docs/evidence/"]             # 선택. 이 경로의 ID 는 산출물로 세지 않는다
    }

규칙:
  · 선언이 없으면 킷 표준 기본값이다. 기존 프로젝트의 동작은 바뀌지 않는다.
  · 선언이 계약에 맞지 않으면 **기본값으로 읽고 어긋난 필드를 오류로 보고한다.**
    일부 필드만 골라 쓰지 않는다 — 반쯤 맞는 구조로 읽으면 수치가 조용히 틀린다.
  · 모르는 필드는 무시한다(다음 버전 필드가 있어도 v1 도구가 깨지지 않게).

이 파일은 두 곳에 같은 내용으로 있다 — 프로젝트에 설치되는 `core/scripts/kit_layout.py` 와
기준서 스킬의 `plugin/skills/planning-baseline/scripts/kit_layout.py`. 스킬은 프로젝트의 킷
버전과 무관하게 동작해야 해서 사본을 둔다. 두 사본이 같은지는 tests/test_kit_layout.py 가 본다.

CLI (check-docs.sh 가 쓴다):
    python3 scripts/kit_layout.py shell [프로젝트 루트]   # bash 변수로 출력
    python3 scripts/kit_layout.py json  [프로젝트 루트]   # 판독 결과 JSON
"""
import json
import re
import shlex
import sys
from pathlib import Path

CONTRACT_VERSION = 1
ORDERS = ("type-first", "domain-first")
DEFAULT_LAYOUT = {
    "version": 1,
    "id": {"order": "type-first"},
    "domains": {"root": "docs/domains/{domain}", "codes": []},
    "prototypeRoots": ["prototype/"],
    "referenceOnly": [],
}
CODE_RE = re.compile(r"^[A-Z][A-Z0-9]*$")
PLACEHOLDERS = ("{domain}", "{DOMAIN}")
ARTIFACT_TYPES = ("REQ", "POL", "SCR", "FLOW", "TC")


def _copy_default() -> dict:
    return json.loads(json.dumps(DEFAULT_LAYOUT))


def _path_error(value, field: str):
    """경로 한 개를 검사한다. 맞으면 None, 틀리면 오류 문장."""
    if not isinstance(value, str) or not value.strip():
        return f"{field}: 빈 경로는 쓸 수 없다"
    if value != value.strip():
        return f"{field}: 앞뒤 공백이 있다 — {value!r}"
    if "\\" in value:
        return f"{field}: 구분자는 '/' 만 쓴다 — {value!r}"
    if value.startswith("/") or re.match(r"^[A-Za-z]:", value):
        return f"{field}: 절대 경로는 쓸 수 없다 — {value!r}"
    parts = value.rstrip("/").split("/")
    if any(p in ("", ".", "..") for p in parts):
        return f"{field}: '..'·'.'·빈 칸은 쓸 수 없다 — {value!r}"
    return None


def _path_list(value, field: str, errors: list):
    if not isinstance(value, list):
        errors.append(f"{field}: 경로 배열이어야 한다")
        return None
    out = []
    for i, item in enumerate(value):
        err = _path_error(item, f"{field}[{i}]")
        if err:
            errors.append(err)
        else:
            out.append(item)
    return out


def validate(raw) -> tuple:
    """layout 선언을 검사한다. (적용할 layout, 오류 목록) 을 돌려준다.
    오류가 하나라도 있으면 적용할 layout 은 킷 표준 기본값이다."""
    errors = []
    if not isinstance(raw, dict):
        return _copy_default(), ["layout: 객체여야 한다"]
    layout = _copy_default()

    version = raw.get("version")
    if isinstance(version, bool) or not isinstance(version, int):
        errors.append("version: 필수 정수다 (지금은 1)")
    elif version != CONTRACT_VERSION:
        errors.append(f"version: {version} 은 이 도구가 모르는 계약이다 (지금은 1)")

    id_block = raw.get("id")
    if not isinstance(id_block, dict) or "order" not in id_block:
        errors.append("id.order: 필수다 (type-first | domain-first)")
    elif id_block.get("order") not in ORDERS:
        errors.append(f"id.order: {id_block.get('order')!r} — type-first | domain-first 중 하나")
    else:
        layout["id"]["order"] = id_block["order"]

    if "domains" in raw:
        domains = raw["domains"]
        if not isinstance(domains, dict):
            errors.append("domains: 객체여야 한다")
        else:
            if "root" in domains:
                root = domains["root"]
                err = _path_error(root, "domains.root")
                if err:
                    errors.append(err)
                else:
                    segs = root.rstrip("/").split("/")
                    hits = [s for s in segs if any(p in s for p in PLACEHOLDERS)]
                    if len(hits) != 1 or hits[0] not in PLACEHOLDERS:
                        errors.append("domains.root: {domain} 또는 {DOMAIN} 을 경로 한 칸으로 정확히 한 번 넣는다 — "
                                      f"{root!r}")
                    else:
                        layout["domains"]["root"] = root.rstrip("/")
            if "codes" in domains:
                codes = domains["codes"]
                if not isinstance(codes, list):
                    errors.append("domains.codes: 문자열 배열이어야 한다")
                else:
                    bad = [c for c in codes if not isinstance(c, str) or not CODE_RE.match(c)]
                    if bad:
                        errors.append(f"domains.codes: 대문자 코드(^[A-Z][A-Z0-9]*$)만 — {bad!r}")
                    else:
                        layout["domains"]["codes"] = list(dict.fromkeys(codes))

    for key in ("prototypeRoots", "referenceOnly"):
        if key in raw:
            paths = _path_list(raw[key], key, errors)
            if paths is not None:
                layout[key] = paths

    if errors:
        return _copy_default(), errors
    return layout, []


def read(root) -> dict:
    """프로젝트의 구조를 정한다.
    {source: "kit"|"default", layout, errors, declared} — declared 는 선언이 있었는지(오류여도 True)."""
    root = Path(root)
    f = root / ".planning" / "kit.json"
    base = {"source": "default", "layout": _copy_default(), "errors": [], "declared": False}
    if not f.is_file():
        return base
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return base  # kit.json 자체가 깨진 것은 이 모듈 소관이 아니다(kit-install doctor 가 본다)
    if not isinstance(data, dict) or "layout" not in data:
        return base
    layout, errors = validate(data["layout"])
    return {"source": "default" if errors else "kit", "layout": layout,
            "errors": errors, "declared": True}


def _under(rel: str, prefixes) -> bool:
    rel = rel.replace("\\", "/")
    for p in prefixes:
        p = p.rstrip("/")
        if rel == p or rel.startswith(p + "/"):
            return True
    return False


def is_reference_only(rel: str, layout: dict) -> bool:
    return _under(rel, layout.get("referenceOnly") or [])


def domain_dirs(root, layout: dict) -> list:
    """선언된 도메인 폴더 [(코드, 상대경로)] — 실재하는 것만, 코드 순."""
    root = Path(root)
    pattern = layout["domains"]["root"]
    segs = pattern.split("/")
    idx = next(i for i, s in enumerate(segs) if s in PLACEHOLDERS)
    upper = segs[idx] == "{DOMAIN}"
    parent = root.joinpath(*segs[:idx]) if idx else root
    tail = segs[idx + 1:]
    codes = layout["domains"].get("codes") or []
    found = {}
    if parent.is_dir():
        for child in sorted(parent.iterdir()):
            if not child.is_dir():
                continue
            name = child.name
            if upper:
                if not CODE_RE.match(name):
                    continue
                code = name
            else:
                if not re.match(r"^[a-z][a-z0-9]*$", name):
                    continue
                code = name.upper()
            if codes and code not in codes:
                continue
            d = child.joinpath(*tail) if tail else child
            if d.is_dir():
                found[code] = d.relative_to(root).as_posix()
    return sorted(found.items())


# ---------- ID 문법 ----------
def id_pattern(kind: str, layout: dict) -> str:
    """산출물 ID 한 개에 맞는 정규식(파이썬). 경계 포함.
    type-first  : REQ-001 · REQ-AUTH-0001 · REQ-AUTH-LOGIN-0001
    domain-first: STR-REQ-001 · STR-REQ-AUTH-0001
      — 번호 뒤에 `-숫자` 가 이어지면 ID 가 아니다(`KYC-REQ-MERGE-2026-11-17` 같은 파일명).
      — 앞 접두사가 없는 `REQ-001` 은 그 프로젝트에서 외부 원본 번호이거나 옛 ID 라 세지 않는다."""
    if layout["id"]["order"] == "domain-first":
        return (r"(?<![A-Za-z0-9-])[A-Z][A-Z0-9]{0,7}-" + kind +
                r"(?:-[A-Z][A-Z0-9]{0,5})?-\d{3,4}(?![A-Za-z0-9]|-\d)")
    return r"\b" + kind + r"-(?:[A-Z][A-Z0-9]{0,5}-){0,2}\d{3,4}\b"


def domain_of(rid: str, layout: dict) -> str:
    parts = rid.split("-")
    if layout["id"]["order"] == "domain-first":
        return parts[0]
    return parts[1] if len(parts) == 3 else "-"


# ---------- CLI ----------
def _shell(root: Path) -> str:
    r = read(root)
    lay = r["layout"]
    q = shlex.quote
    dirs = domain_dirs(root, lay)
    lines = [
        f"LAYOUT_SOURCE={q(r['source'])}",
        f"LAYOUT_DECLARED={1 if r['declared'] else 0}",
        f"LAYOUT_ORDER={q(lay['id']['order'])}",
        f"LAYOUT_ROOT={q(lay['domains']['root'])}",
        "LAYOUT_ERRORS=(" + " ".join(q(e) for e in r["errors"]) + ")",
        "DOMAIN_CODES=(" + " ".join(q(c) for c, _ in dirs) + ")",
        "DOMAIN_DIRS=(" + " ".join(q(d) for _, d in dirs) + ")",
        "REF_ONLY=(" + " ".join(q(p.rstrip("/")) for p in lay["referenceOnly"]) + ")",
        "PROTO_ROOTS=(" + " ".join(q(p.rstrip("/")) for p in lay["prototypeRoots"]) + ")",
    ]
    return "\n".join(lines)


def main(argv) -> int:
    if len(argv) < 2 or argv[1] not in ("shell", "json"):
        print(__doc__.split("CLI")[1] if "CLI" in __doc__ else __doc__, file=sys.stderr)
        return 2
    root = Path(argv[2]) if len(argv) > 2 else Path(".")
    if argv[1] == "shell":
        print(_shell(root))
    else:
        r = read(root)
        r["domainDirs"] = [{"code": c, "path": d} for c, d in domain_dirs(root, r["layout"])]
        print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
