#!/usr/bin/env bash
# migrate-review.sh — 구형식 REVIEW.md(회차 누적 기록)를 v0.7 소진 형식으로 옮길 초안을 만든다.
#
# 왜 있나: v0.7 이전의 REVIEW.md 는 회차를 아래로 쌓기만 했다. 그래서 "지난 지적이 고쳐졌나"를
# 알려면 사람이 회차를 거슬러 읽어야 했다 — 검토를 돌릴수록 읽을 것이 늘어나는 구조다.
# v0.7 은 '열린 지적 표 + 해소 로그'로 바꿨지만, **이미 쌓인 기록을 옮기는 길**이 없었다.
# 실제 프로젝트에서 구형식 회차 9개·57행이 분류되지 못한 채 남아 이 스크립트를 만들었다.
#
# 무엇을 하나 / 하지 않나:
#   · 한다  — 구형식 회차 표의 행을 긁어, 상태 표시로 열린/해소를 갈라 **제안 초안**을 출력한다.
#   · 안 한다 — 등급 확정, 문구 다듬기, 과거 회차 삭제. 등급은 판단이라 사람 몫이고,
#              과거 회차는 역사라 지우지 않는다(위에 요약을 얹을 뿐이다).
#
# 표를 읽는 법 (머리행 기준 — 열 위치를 추측하지 않는다):
#   구형식 표는 열 구성이 회차마다 다르다. `| # | 위치 | 문제 | 제안 | 상태 |` 도 있고
#   `| # | 항목 | 처리 |`(상태 열 자체가 없음)도 있다. 마지막 칸을 상태로 가정하면
#   처리 내용을 상태로 읽어 **완료된 항목이 열린 지적으로 되살아난다**. 그래서 머리행의
#   열 이름으로 위치를 잡고, 상태 열이 없으면 감싼 제목(`### 🟩 처리완료`)을 근거로 쓴다.
#
# 판정 규칙 (기계적으로만):
#   상태 칸(또는 감싼 제목)에 🟩 → 해소 로그 후보. 단 **재검출로 확인한 해소가 아니다.**
#     그래서 확인일에 '구형식 이관 — 당시 기록 기준'을 붙인다. 다음 검토에서 재검출되면 다시 열린다.
#   그 외(🟥 미결 · 🟨 진행 · ⬜ 결정대기 · ➖ 보류/대기/협의 · 빈칸) → 열린 지적 후보.
#   등급은 감싼 제목의 🔴🟡🟢 에서, 없으면 행 안에서 찾는다. 그래도 없으면 `?` 로 두고
#   사람이 정하게 남긴다 — 추측해서 채우지 않는다.
#
# 사용:
#   bash scripts/migrate-review.sh          # 제안 초안만 출력 (기본 — 아무 파일도 고치지 않는다)
#   bash scripts/migrate-review.sh --write  # 열린 지적 표·해소 로그에 반영 + 이관한 회차에 표시
#
# --write 는 **사람이 초안을 보고 승인한 뒤에** 쓴다. 열린 지적 쪽에 등급 `?` 가 남아 있으면
# 거부한다 — 등급은 처리 권한이라, 누가 고칠지 모르는 행을 표에 넣으면 아무도 안 본다.
set -uo pipefail
cd "$(dirname "$0")/.."

WRITE=0
[ "${1:-}" = "--write" ] && WRITE=1

[ -f docs/REVIEW.md ] || { echo "✗ docs/REVIEW.md 없음 — spec-verify 팩이 설치된 프로젝트에서 실행한다."; exit 1; }

python3 - "$WRITE" <<'PYEOF'
import re, sys, pathlib
from collections import defaultdict

write = sys.argv[1] == "1"
path = pathlib.Path("docs/REVIEW.md")
text = path.read_text(encoding="utf-8")
lines = text.splitlines()

ROUND    = re.compile(r"^##\s+(\d{4})-(\d{2})-(\d{2})\s*[—-]\s*(.*)$")
HEADING  = re.compile(r"^#{3,6}\s+(.*)$")
SEP      = re.compile(r"^\|[\s:|-]+\|?\s*$")
GRADE    = re.compile(r"[🔴🟡🟢]")
MIGRATED = "> ⤴ v0.7 형식으로 이관됨"

def cells_of(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]

# ---------- 1) 구형식 회차의 표 행 수집 ----------
# 열린 지적 표·해소 로그는 첫 회차 제목 위에 있다. 거기부터 아래만 본다.
start = next((i for i, l in enumerate(lines) if ROUND.match(l)), None)
if start is None:
    print("본문에서 `## YYYY-MM-DD — …` 형태의 회차를 찾지 못했다. 옮길 구형식 기록이 없다.")
    sys.exit(0)

rounds = []
cur = None
heading = ""
cols = None            # {이름: 인덱스}
for i in range(start, len(lines)):
    line = lines[i]

    m = ROUND.match(line)
    if m:
        y, mo, d, title = m.groups()
        cur = {"date": f"{y}-{mo}-{d}", "key": f"{y}{mo}{d}", "title": title.strip(),
               "line": i, "migrated": False, "rows": []}
        rounds.append(cur)
        heading, cols = "", None
        continue
    if cur is None:
        continue
    if line.strip().startswith(MIGRATED):
        cur["migrated"] = True
        continue

    h = HEADING.match(line)
    if h:
        heading, cols = h.group(1), None
        continue

    if not line.startswith("|"):
        if not line.strip():
            cols = None          # 빈 줄이면 표가 끝난 것으로 본다
        continue
    if SEP.match(line):
        continue

    c = cells_of(line)
    if cols is None:
        # 다음 줄이 구분선이면 머리행이다.
        if i + 1 < len(lines) and SEP.match(lines[i + 1]):
            cols = {name: idx for idx, name in enumerate(c)}
            continue
        cols = {}                # 머리행 없이 시작한 표 — 열 이름을 모른다

    def pick(*names):
        for n in names:
            if n in cols and cols[n] < len(c):
                return c[cols[n]]
        return ""

    status   = pick("상태")
    location = pick("위치", "항목", "내용")
    problem  = pick("문제", "내용", "처리", "항목")
    if not (location or problem):
        continue
    if location == problem:
        problem = pick("문제", "처리")
        if problem == location:
            problem = ""

    grade = ""
    g = GRADE.search(heading) or GRADE.search(line)
    if g:
        grade = g.group(0)

    # 상태 열이 없으면 감싼 제목이 근거다: '🟩 처리완료' 아래 행은 처리된 것이다.
    if not status and "🟩" in heading:
        status = "🟩 (제목 기준)"

    cur["rows"].append({"status": status, "location": location,
                        "problem": problem, "grade": grade or "?"})

pending  = [r for r in rounds if r["rows"] and not r["migrated"]]
tableless = [r for r in rounds if not r["rows"] and not r["migrated"]]
if not pending:
    print("✅ 옮길 구형식 회차가 없다. (표가 없거나 이미 전부 이관됨)")
    sys.exit(0)

# ---------- 2) 열린 / 해소 분류 ----------
def carried(key):
    """이 회차 이후로 몇 번의 회차가 더 지났나 = 이월 횟수."""
    return sum(1 for r in rounds if r["key"] > key)

def trim(s, n=110):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"

seq = defaultdict(int)   # 같은 날짜에 회차가 둘 이상이면 ID 가 겹친다 — 날짜별로 센다
open_rows, done_rows = [], []
for r in pending:
    for row in r["rows"]:
        seq[r["key"]] += 1
        rid = f"RV-{r['key']}-{seq[r['key']]:02d}"
        body = trim(" · ".join(x for x in (row["location"], row["problem"]) if x))
        if "🟩" in row["status"]:
            # 해소 로그의 등급은 이력 표시다. 모르면 `-` 로 둔다 — 처리 권한을 가르는 자리가 아니라서,
            # 여기서 사람을 붙잡으면 이관 자체가 막힌다. 등급이 꼭 필요한 것은 '열린 지적' 쪽이다.
            done_rows.append((rid, row["grade"].replace("?", "-"), body,
                              f"{r['date']} (구형식 이관 — 당시 기록 기준·재검출 확인 없음)"))
        else:
            n = carried(r["key"])
            open_rows.append((rid, row["grade"], f"구형식 이관 ({r['date']})",
                              trim(row["location"] or r["title"], 46),
                              trim(row["problem"] or row["location"]) +
                              f" *(원 상태: {row['status'] or '표기 없음'})*",
                              f"{n}회" + (" ⚠️" if n >= 3 else "")))

unknown = sum(1 for x in open_rows if x[1] == "?")   # 열린 지적만 — 등급 = 처리 권한

# ---------- 3) 출력 ----------
print(f"구형식 회차 {len(pending)}개 · 행 {len(open_rows) + len(done_rows)}건 "
      f"→ 열린 {len(open_rows)} · 해소 {len(done_rows)} · 열린 것 중 등급 미상 {unknown}")
if tableless:
    print(f"표가 없어 옮기지 못한 회차 {len(tableless)}개 — 서술형 기록이라 사람이 읽고 판단한다:")
    for r in tableless:
        print(f"    · {r['date']} {trim(r['title'], 60)}")
print()
print("### 열린 지적 표에 넣을 행")
print("| ID | 등급 | 축 | 위치 | 무엇이 문제인가 | 이월 |")
print("| --- | --- | --- | --- | --- | --- |")
for x in open_rows:
    print("| " + " | ".join(x) + " |")
print()
print("### 해소 로그에 넣을 행")
print("| ID | 등급 | 무엇이었나 | 해소 확인일 |")
print("| --- | --- | --- | --- |")
for x in done_rows:
    print("| " + " | ".join(x) + " |")
print()

if unknown:
    print(f"⚠️  열린 지적 중 등급 미상 {unknown}건 — 감싼 제목·행 어디에도 🔴🟡🟢 가 없어 `?` 로 두었다.\n"
          "    등급은 처리 권한이라 추측하지 않는다. **사람이 정해야 --write 가 열린다.**")
print("⚠️  🟩 로 옮긴 것은 '재검출되지 않음'으로 확인한 해소가 아니다. 다음 검토에서 나오면 다시 열린다.")
print("⚠️  과거 회차 본문은 지우지 않는다 — 이관 표시만 붙는다(역사는 남긴다).")

if not write:
    print("\n초안이다 — 아무 파일도 고치지 않았다. 사람이 확인한 뒤: bash scripts/migrate-review.sh --write")
    sys.exit(0)

# ---------- 4) 반영 ----------
if unknown:
    print("\n✗ 열린 지적 중 등급 미상이 남아 있어 반영하지 않았다. 등급 = 처리 권한이라\n"
          "  누가 고칠 것인지 정하지 않은 채로 표에 넣으면 그 행은 아무도 안 본다.\n"
          "  원본 회차의 제목에 등급(🔴🟡🟢)을 넣고 다시 실행하거나, 해당 행만 손으로 옮긴다.")
    sys.exit(1)

def append_to_table(t, heading, rows, ncol):
    """지정 섹션의 **표 끝**에 행을 덧붙인다.

    섹션 끝에 붙이면 안 된다 — 그 아래에는 안내 인용문(`>`)이나 구분선(`---`)이 있어서,
    행이 표 밖으로 나가 렌더링되지 않는다. 표의 마지막 줄을 찾아 그 뒤에 넣는다."""
    lines = t.splitlines()
    start = next((i for i, l in enumerate(lines)
                  if l.startswith("## ") and heading in l), None)
    if start is None:
        print(f"  ⚠️  '## {heading}' 섹션을 찾지 못해 건너뜀")
        return t, False

    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("## ")), len(lines))

    tbl = [i for i in range(start + 1, end) if lines[i].startswith("|")]
    if not tbl:
        print(f"  ⚠️  '## {heading}' 안에서 표를 찾지 못해 건너뜀")
        return t, False

    # 표 안의 빈 자리표시 행은 치운다(뒤에서부터 지워야 인덱스가 안 밀린다)
    drop = [i for i in tbl
            if len(cells_of(lines[i])) == ncol and not any(cells_of(lines[i]))]
    last = tbl[-1]
    for i in sorted(drop, reverse=True):
        del lines[i]
        if i < last:
            last -= 1
    if drop and last in drop:
        last = max(i for i in tbl if i not in drop and i <= last)

    body = ["| " + " | ".join(r) + " |" for r in rows]
    # 표 바로 뒤가 빈 줄이 아니면 한 줄 띄운다 — 붙여 두면 다음 문단·제목이 표에 먹힌다.
    if last + 1 < len(lines) and lines[last + 1].strip():
        body.append("")
    return "\n".join(lines[: last + 1] + body + lines[last + 1:]) + "\n", True

new = text
new, ok1 = append_to_table(new, "열린 지적", open_rows, 6)
new, ok2 = append_to_table(new, "해소 로그", done_rows, 4)
if not (ok1 and ok2):
    sys.exit(1)

# 이관한 회차 제목 아래에 표시 (아래에서 위로 넣어야 줄 번호가 안 밀린다)
nl = new.splitlines()
for r in sorted(pending, key=lambda r: -r["line"]):
    idx = next((i for i, l in enumerate(nl) if l == lines[r["line"]]), None)
    if idx is None:
        continue
    n_open = sum(1 for x in open_rows if x[0].startswith(f"RV-{r['key']}-"))
    n_done = sum(1 for x in done_rows if x[0].startswith(f"RV-{r['key']}-"))
    nl.insert(idx + 1, f"\n{MIGRATED} — 열린 {n_open} · 해소 {n_done}. "
                       f"위 '열린 지적' 표와 '해소 로그'에서 본다. 아래 본문은 근거로 남긴 원문이다.")

path.write_text("\n".join(nl) + "\n", encoding="utf-8")
print("\n✅ docs/REVIEW.md 반영. 다음: 열린 지적 표를 읽고 이번 회차 검토에 태운다 — "
      "재검출되지 않는 것부터 해소로 확정된다.")
PYEOF
