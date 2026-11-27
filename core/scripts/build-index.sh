#!/usr/bin/env bash
# build-index.sh — 본문(REQ)에서 docs/INDEX.md 의 표를 재생성한다.
#
# 왜 있나: rules/methodology/indexing.md 가 "INDEX.md 를 손으로 유지하면 결국 깨진다"고
# 경고하면서 이 스크립트를 전제해 왔다. 선언만 있고 실행체가 없던 자리를 메운다.
#
# 원칙 (indexing.md §1·§5):
#   · 본문이 단일 진실, INDEX 는 미러. 이 스크립트는 **미러만** 다시 그린다.
#   · 본문은 절대 고치지 않는다.
#   · INDEX 의 서문·갱신 방법·Deprecated 표·부록은 그대로 둔다 —
#     "## 기능 요건" / "## 비기능 요건" 섹션의 표만 교체한다.
#
# 사용:
#   bash scripts/build-index.sh            # 미리보기 (기본 — 아무 파일도 고치지 않는다)
#   bash scripts/build-index.sh --write    # docs/INDEX.md 에 반영
#   bash scripts/build-index.sh STR [--write]   # 구조 선언 프로젝트에서 한 도메인만
#
# 구조 선언(.planning/kit.json 의 layout — indexing.md §1.5)이 있으면:
#   · 도메인 폴더(예: docs/STR/)에 INDEX.md 가 있으면 그 도메인 요건은 그 INDEX 로 간다.
#     없으면 루트 docs/INDEX.md 로 간다(킷 표준과 같다).
#   · ID 는 선언된 순서로 읽는다(도메인 우선이면 `### STR-REQ-001 — 제목`).
#   · INDEX 에 '## 기능 요건'·'## 비기능 요건' 절이 없으면 머리글이 킷 양식(ID·제목·도메인·상태…)과 같은
#     첫 표만 교체한다. 다른 양식의 표만 있는 INDEX 는 건드리지 않고 알린다(프로젝트가 정한 목차일 수 있다).
#
# 읽는 곳: docs/REQ.md · docs/domains/*/REQ.md · docs/domains/*.md 의 `### REQ-...` 항목
# 기능/비기능 판정: 일련번호가 1로 시작하면 비기능 (REQ-1xx · REQ-{DOM}-1xxx)
#                   — rules/methodology/indexing.md 의 번호 규약을 따른다.
set -uo pipefail
cd "$(dirname "$0")/.."

WRITE=0; ONLY=""
for a in "$@"; do
  case "$a" in
    --write) WRITE=1 ;;
    *) ONLY="$a" ;;
  esac
done

if [ -f .planning/kit.json ] && grep -q '"layout"' .planning/kit.json; then
  python3 - "$WRITE" "$ONLY" <<'PYEOF'
import re, sys, pathlib
sys.path.insert(0, "scripts")
import kit_layout as kl

write = sys.argv[1] == "1"
only = sys.argv[2]
r = kl.read(".")
if r["errors"]:
    print("✗ 구조 선언(.planning/kit.json 의 layout)이 계약에 맞지 않는다 — 인덱스를 만들지 않는다:")
    for e in r["errors"]:
        print(f"  · {e}")
    sys.exit(1)
lay = r["layout"]
docs = pathlib.Path("docs")
ITEM = re.compile(r"^###\s+(\S+)\s+—\s+(.+?)\s*$")
ID_OK = re.compile(kl.id_pattern("REQ", lay))
META = re.compile(r"^-\s*status:\s*(\S+)\s*·\s*priority:\s*(\S+)\s*·\s*milestone:\s*(\S+)\s*·\s*owner:\s*(.+?)\s*$")
LABELS = re.compile(r"^-\s*labels:\s*(.+?)\s*$")
HEAD = ("| ID | 제목 | 도메인 | 상태 | 우선순위 | 마일스톤 | 소유자 | 라벨 | 파일 |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |")

def anchor(rid, title):
    raw = f"{rid} — {title}".lower()
    raw = re.sub(r"[^\w\s-]", "", raw, flags=re.UNICODE)
    return "".join("-" if ch.isspace() else ch for ch in raw).strip("-")

def collect(sources, base):
    rows, seen, dupes = [], {}, []
    for src in sources:
        if not src.is_file() or kl.is_reference_only(src.as_posix(), lay):
            continue
        rel = pathlib.Path(src).relative_to(base).as_posix()
        in_code, cur = False, None
        for line in src.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            m = ITEM.match(line)
            if m:
                rid = m.group(1)
                if not ID_OK.fullmatch(rid):
                    cur = None
                    continue
                cur = {"id": rid, "title": m.group(2), "file": rel,
                       "status": "", "priority": "", "milestone": "", "owner": "", "labels": ""}
                if rid in seen:
                    dupes.append((rid, seen[rid], rel))
                else:
                    seen[rid] = rel
                    rows.append(cur)
                continue
            if line.startswith("#"):
                cur = None
            if cur is None:
                continue
            mm = META.match(line)
            if mm:
                cur["status"], cur["priority"], cur["milestone"], cur["owner"] = (x.strip() for x in mm.groups())
                continue
            ml = LABELS.match(line)
            if ml:
                cur["labels"] = ml.group(1).strip()
    return rows, dupes

def serial_of(rid):
    return rid.split("-")[-1]

def render(r):
    a = anchor(r["id"], r["title"])
    link = f"[{r['file']}#{r['id'].lower()}](./{r['file']}#{a})"
    cells = [r["id"], r["title"], kl.domain_of(r["id"], lay),
             r["status"] or "*(TODO)*", r["priority"] or "*(TODO)*",
             r["milestone"] or "*(TODO)*", r["owner"] or "*(TODO)*",
             r["labels"] or "-", link]
    return "| " + " | ".join(cells) + " |"

def is_nfr(r):
    s = serial_of(r["id"])
    return s.startswith("1") and len(s) in (3, 4)

def replace_section(t, heading, body):
    pat = re.compile(r"(^##\s+" + re.escape(heading) + r"\s*\n)(.*?)(?=^##\s|\Z)", re.M | re.S)
    m = pat.search(t)
    if not m:
        return t, False
    return t[:m.start(2)] + body + "\n\n" + t[m.end(2):], True

def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]

KIT_HEAD = cells(HEAD.split("\n")[0])

def replace_first_table(t, body):
    """머리글이 킷 양식과 같은 첫 표(머리·구분·행)를 body 로 바꾼다.
    `| ID |` 로 시작해도 칸이 다른 표(원문 링크·우선순위만 둔 목차 등)는 프로젝트 양식이라 건드리지 않는다."""
    lines = t.split("\n")
    for i, line in enumerate(lines):
        if cells(line) == KIT_HEAD and i + 1 < len(lines) and re.match(r"^\|\s*:?-{3,}", lines[i + 1]):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            return "\n".join(lines[:i] + body.split("\n") + lines[j:]), True
    return t, False

# ---------- 대상 INDEX 별로 본문을 모은다 ----------
targets = []   # (index_path, [sources], label)
root_sources = [docs / "REQ.md"]
dirs = kl.domain_dirs(".", lay)
if only and only not in [c for c, _ in dirs]:
    print(f"✗ 도메인 {only} 를 찾지 못했다 — 선언된 도메인: {', '.join(c for c, _ in dirs) or '없음'}")
    sys.exit(2)
for code, d in dirs:
    d = pathlib.Path(d)
    srcs = sorted(p for p in d.rglob("REQ.md") if not kl.is_reference_only(p.as_posix(), lay))
    if not srcs:
        continue
    if (d / "INDEX.md").is_file():
        if not only or only == code:
            targets.append((d / "INDEX.md", srcs, code))
    else:
        root_sources += srcs
if not only and (docs / "INDEX.md").is_file():
    targets.insert(0, (docs / "INDEX.md", root_sources, "루트"))

if not targets:
    print("✗ 갱신할 INDEX.md 가 없다 — 도메인 폴더나 docs/ 에 INDEX.md 를 먼저 둔다.")
    sys.exit(1)

failed = changed = 0
for index_path, sources, label in targets:
    rows, dupes = collect(sources, index_path.parent)
    n_src = len([s for s in sources if s.is_file()])
    if not rows:
        if label == "루트":
            continue   # 도메인으로 보낸 이동 안내만 있는 루트 — 고칠 것이 없다
        print(f"✗ [{label}] 본문에서 요건 항목(`### ID — 제목`)을 찾지 못했다.")
        failed += 1
        continue
    rows.sort(key=lambda r: (kl.domain_of(r["id"], lay), serial_of(r["id"])))
    text = index_path.read_text(encoding="utf-8")
    fr = [render(r) for r in rows if not is_nfr(r)]
    nfr = [render(r) for r in rows if is_nfr(r)]
    new_text, ok1 = replace_section(text, "기능 요건", HEAD + "\n" + "\n".join(fr))
    new_text, ok2 = replace_section(new_text, "비기능 요건", HEAD + "\n" + "\n".join(nfr))
    if ok1 and ok2:
        print(f"[{label}] {index_path} — 본문 항목 {len(rows)}건 (기능 {len(fr)} · 비기능 {len(nfr)}) — 출처 {n_src}개 파일")
    elif not ok1 and not ok2:
        new_text, ok = replace_first_table(text, HEAD + "\n" + "\n".join(render(r) for r in rows))
        if not ok:
            print(f"! [{label}] {index_path} 에 킷 양식 표(| ID | 제목 | 도메인 | 상태 | …)가 없어 건드리지 않았다 — 프로젝트 양식 목차로 본다.")
            continue
        print(f"[{label}] {index_path} — 본문 항목 {len(rows)}건 (표 하나) — 출처 {n_src}개 파일")
    else:
        print(f"✗ [{label}] {index_path} 에 '## 기능 요건'·'## 비기능 요건' 중 하나만 있다 — 둘 다 두거나 둘 다 뺀다.")
        failed += 1
        continue
    for rid, first, second in dupes:
        print(f"  ✗ 중복 ID {rid} — {first} 와 {second} 양쪽에 있다. 본문을 먼저 고친다(INDEX 로는 못 고친다).")
    if new_text == text:
        print("  ✅ 이미 본문과 일치한다.")
        continue
    changed += 1
    if write:
        index_path.write_text(new_text, encoding="utf-8")
        print(f"  ✅ {index_path} 갱신.")
    else:
        import difflib
        for line in difflib.unified_diff(text.splitlines(), new_text.splitlines(),
                                         fromfile=f"{index_path} (현재)", tofile=f"{index_path} (재생성)", lineterm=""):
            print(line)

if changed and not write:
    print("\n미리보기다 — 아무 파일도 고치지 않았다. 반영: bash scripts/build-index.sh " + (only + " " if only else "") + "--write")
elif changed and write:
    print("다음: bash scripts/check-docs.sh 로 §6 정합성 확인 후 같은 커밋에 담는다.")
sys.exit(1 if failed else 0)
PYEOF
  exit $?
fi

[ -f docs/INDEX.md ] || { echo "✗ docs/INDEX.md 없음 — core 가 설치된 프로젝트에서 실행한다."; exit 1; }

python3 - "$WRITE" <<'PYEOF'
import re, sys, pathlib

write = sys.argv[1] == "1"
docs = pathlib.Path("docs")
index_path = docs / "INDEX.md"

# ---------- 1) 본문 수집 ----------
sources = [docs / "REQ.md"]
sources += sorted(docs.glob("domains/*/REQ.md"))
sources += sorted(p for p in docs.glob("domains/*.md") if p.name != "_template.md")

ITEM = re.compile(r"^###\s+(REQ-[A-Z0-9-]+)\s+—\s+(.+?)\s*$")
META = re.compile(r"^-\s*status:\s*(\S+)\s*·\s*priority:\s*(\S+)\s*·\s*milestone:\s*(\S+)\s*·\s*owner:\s*(.+?)\s*$")
LABELS = re.compile(r"^-\s*labels:\s*(.+?)\s*$")

def anchor(rid, title):
    """GitHub 자동 앵커 규칙 — 소문자화 → 앵커 불가 문자 제거 → 공백을 하이픈으로.
    연속 하이픈을 합치지 않는다: `### REQ-001 — 키워드` 는 em dash 가 빠지며 공백 2칸이 남아
    `req-001--키워드` 가 된다. 합쳐 버리면 실제 앵커와 어긋나 링크가 죽는다."""
    raw = f"{rid} — {title}".lower()
    raw = re.sub(r"[^\w\s-]", "", raw, flags=re.UNICODE)
    return "".join("-" if ch.isspace() else ch for ch in raw).strip("-")

def domain_of(rid):
    parts = rid.split("-")
    return parts[1] if len(parts) == 3 else "-"

def serial_of(rid):
    return rid.split("-")[-1]

rows, seen, dupes = [], {}, []
for src in sources:
    if not src.is_file():
        continue
    rel = src.relative_to(docs).as_posix()
    lines = src.read_text(encoding="utf-8").splitlines()
    in_code = False
    cur = None
    for line in lines:
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = ITEM.match(line)
        if m:
            cur = {"id": m.group(1), "title": m.group(2), "file": rel,
                   "status": "", "priority": "", "milestone": "", "owner": "", "labels": ""}
            if cur["id"] in seen:
                dupes.append((cur["id"], seen[cur["id"]], rel))
            else:
                seen[cur["id"]] = rel
                rows.append(cur)
            continue
        if cur is None:
            continue
        mm = META.match(line)
        if mm:
            cur["status"], cur["priority"], cur["milestone"], cur["owner"] = (x.strip() for x in mm.groups())
            continue
        ml = LABELS.match(line)
        if ml:
            cur["labels"] = ml.group(1).strip()

if not rows:
    print("✗ 본문에서 `### REQ-...` 항목을 찾지 못했다. docs/REQ.md 의 항목 헤더 규약을 확인한다.")
    sys.exit(1)

# ---------- 2) 행 렌더 ----------
HEAD = ("| ID | 제목 | 도메인 | 상태 | 우선순위 | 마일스톤 | 소유자 | 라벨 | 파일 |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |")

def render(r):
    a = anchor(r["id"], r["title"])
    # 링크 텍스트는 짧게(파일#id), href 는 실제 앵커까지 — 기존 INDEX 표기와 동일하게 맞춘다.
    link = f"[{r['file']}#{r['id'].lower()}](./{r['file']}#{a})"
    cells = [r["id"], r["title"], domain_of(r["id"]),
             r["status"] or "*(TODO)*", r["priority"] or "*(TODO)*",
             r["milestone"] or "*(TODO)*", r["owner"] or "*(TODO)*",
             r["labels"] or "-", link]
    return "| " + " | ".join(cells) + " |"

def is_nfr(r):
    s = serial_of(r["id"])
    return s.startswith("1") and len(s) in (3, 4)

rows.sort(key=lambda r: (domain_of(r["id"]), serial_of(r["id"])))
fr = [render(r) for r in rows if not is_nfr(r)]
nfr = [render(r) for r in rows if is_nfr(r)]

# ---------- 3) INDEX 의 두 섹션만 교체 ----------
text = index_path.read_text(encoding="utf-8")

def replace_section(t, heading, body):
    pat = re.compile(r"(^##\s+" + re.escape(heading) + r"\s*\n)(.*?)(?=^##\s|\Z)", re.M | re.S)
    m = pat.search(t)
    if not m:
        print(f"  ⚠️  '## {heading}' 섹션을 찾지 못해 건너뜀")
        return t, False
    return t[:m.start(2)] + body + "\n\n" + t[m.end(2):], True

new_text = text
new_text, ok1 = replace_section(new_text, "기능 요건", HEAD + "\n" + ("\n".join(fr) if fr else ""))
new_text, ok2 = replace_section(new_text, "비기능 요건", HEAD + "\n" + ("\n".join(nfr) if nfr else ""))

# ---------- 4) 보고 ----------
print(f"본문 항목 {len(rows)}건 (기능 {len(fr)} · 비기능 {len(nfr)}) — 출처 {len([s for s in sources if s.is_file()])}개 파일")
for rid, first, second in dupes:
    print(f"  ✗ 중복 ID {rid} — {first} 와 {second} 양쪽에 있다. 본문을 먼저 고친다(INDEX 로는 못 고친다).")

if not (ok1 and ok2):
    sys.exit(1)

if new_text == text:
    print("✅ INDEX 가 본문과 이미 일치한다. 고칠 것 없음.")
    sys.exit(0)

if write:
    index_path.write_text(new_text, encoding="utf-8")
    print("✅ docs/INDEX.md 갱신. 다음: bash scripts/check-docs.sh 로 §6 정합성 확인 후 같은 커밋에 담는다.")
else:
    import difflib
    diff = difflib.unified_diff(text.splitlines(), new_text.splitlines(),
                                fromfile="docs/INDEX.md (현재)", tofile="docs/INDEX.md (재생성)", lineterm="")
    for line in diff:
        print(line)
    print("\n미리보기다 — 아무 파일도 고치지 않았다. 반영: bash scripts/build-index.sh --write")
PYEOF
