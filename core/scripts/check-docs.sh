#!/usr/bin/env bash
# 문서·정합성 검증 (planning-kit core).
#   - 킷 기본 골격 파일이 모두 있나
#   - CLAUDE.md → behavior.md → rules/methodology 자동 로드 체인이 살아 있나
#   - AGENTS.md 심링크 (다른 AI 도구 병용 시 선택) — 없으면 정상, 잘못 가리키면 실패
#   - methodology 내부 상호 링크 (README ↔ templates ↔ indexing)
#   - `(TODO …)` 플레이스홀더 잔여 수 — Phase 1 채움 진행 신호
#   - 수용 기준 문형 (경고만 — templates.md ★ 수용 기준 문형)
#   - 인덱스 정합성 (rules/methodology/indexing.md 기반)
#       · ID 포맷 (REQ-### 또는 REQ-{DOMAIN}-#### — 도메인 우선 선언 시 {DOMAIN}-REQ-###)
#       · 본문 ↔ INDEX.md 동기화 (집합 차이)
#       · 중복 ID
#       · 추적 끊김 (TC → REQ, REQ → TC/SCR)
#       · ROADMAP.md 존재
#   - 프로젝트 고유 검사는 `scripts/check-project.sh` 에 적는다 (킷이 덮지 않는 자리)
# 사용: bash scripts/check-docs.sh   (루트 어디서 호출해도 OK)
# 종료 코드: 0 = 통과 (warning 무관), 1 = 한 가지라도 실패

set -uo pipefail
cd "$(dirname "$0")/.."

FAIL=0
ok()      { printf '  \033[32m✓\033[0m %s\n' "$*"; }
warn()    { printf '  \033[33m!\033[0m %s\n' "$*"; }
miss()    { printf '  \033[31m✗\033[0m %s\n' "$*"; FAIL=$((FAIL+1)); }
section() { printf '\n== %s ==\n' "$*"; }

section "1. 킷 기본 골격 파일 존재"
# (트랙별 골격은 아래에서 결정한다)
# core 만 설치한 프로젝트도 ALL GREEN 이 나와야 한다.
# 종전에는 designspec·spec-verify 팩 파일이 이 목록에 섞여 있어, 팩을 안 깐 프로젝트가
# 항상 13건 실패로 떴다 — "골격이 없다"가 아니라 "안 깐 팩이 없다"는 뜻이었으므로 잘못된 실패다.
# 팩 파일은 그 팩이 설치돼 있을 때만 본다(설치 여부는 .planning/kit.json → 없으면 대표 파일 존재로 판정).
# 트랙에 따라 골격이 다르다. `.planning/kit.json` 이 단일 근거 —
# 없으면(구버전 프로젝트) standard + 코드 레이어 있음으로 본다(종전 동작 유지).
TRACK=standard
CODE_LAYER=1
if [ -f .planning/kit.json ]; then
  grep -q '"track"[[:space:]]*:[[:space:]]*"lite"'  .planning/kit.json && TRACK=lite
  grep -q '"track"[[:space:]]*:[[:space:]]*"large"' .planning/kit.json && TRACK=large
  grep -q '"codeLayer"[[:space:]]*:[[:space:]]*false' .planning/kit.json && CODE_LAYER=0
fi

# 구조 선언 — .planning/kit.json 의 layout (rules/methodology/indexing.md §1.5)
# 선언이 없으면 아래 변수는 기본값 그대로이고, 모든 검사가 종전과 똑같이 돈다.
# 선언이 있을 때만 도메인 폴더(docs/{DOMAIN} 등)와 도메인 우선 ID(STR-REQ-001)로 읽는다.
LAYOUT_DECLARED=0; LAYOUT_SOURCE=default; LAYOUT_ORDER=type-first; LAYOUT_ROOT=''
LAYOUT_ERRORS=(); DOMAIN_CODES=(); DOMAIN_DIRS=(); REF_ONLY=(); PROTO_ROOTS=(prototype)
LAYOUT_LOAD_FAIL=0
if [ -f .planning/kit.json ] && grep -q '"layout"' .planning/kit.json; then
  if LAYOUT_SH=$(python3 scripts/kit_layout.py shell . 2>/dev/null); then
    eval "$LAYOUT_SH"
  else
    LAYOUT_LOAD_FAIL=1
  fi
fi
DECL=0; [ "$LAYOUT_SOURCE" = kit ] && DECL=1

# 참조 전용 경로(layout.referenceOnly) 아래 파일을 걸러 낸다 — 근거 자료의 ID 는 산출물이 아니다
not_ref_only() {
  local f r skip
  while IFS= read -r f; do
    [ -z "$f" ] && continue
    skip=0
    for r in ${REF_ONLY[@]+"${REF_ONLY[@]}"}; do
      case "$f" in "$r"|"$r"/*) skip=1; break ;; esac
    done
    [ "$skip" = 0 ] && printf '%s\n' "$f"
  done
}

# 도메인 폴더 안에서 이름 패턴에 맞는 파일 — 선언이 있으면 선언된 도메인 폴더, 없으면 docs/domains (종전 그대로)
domain_find() {  # $@ = -name 패턴들 (하나 이상이면 OR)
  local d expr=() n
  for n in "$@"; do [ ${#expr[@]} -gt 0 ] && expr+=(-o); expr+=(-name "$n"); done
  if [ "$DECL" = 1 ]; then
    for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do
      find "$d" \( "${expr[@]}" \) 2>/dev/null | sort
    done | not_ref_only
  else
    find docs/domains \( "${expr[@]}" \) 2>/dev/null
  fi
}

# 루트 docs/ 의 기획 문서가 도메인 폴더에 있는가 (선언된 구조에서 §1 골격 판정)
in_domain() {  # $1 = docs/... 경로. 찾으면 첫 위치를 출력
  local rel="${1#docs/}" d f
  for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do
    case "$rel" in
      screens/SCR-001.md) f=$(find "$d/screens" -name '*SCR*.md' 2>/dev/null | sort | head -1) ;;
      flows/FLOW-001.md)  f=$(find "$d/flows" -name '*FLOW*.md' 2>/dev/null | sort | head -1) ;;
      *) f=""; [ -e "$d/$rel" ] && f="$d/$rel" ;;
    esac
    [ -n "$f" ] && { printf '%s' "$f"; return 0; }
  done
  return 1
}

# 어느 트랙에서나 있어야 하는 것 — 킷의 뼈대
PATHS=(
  CLAUDE.md ROADMAP.md SETUP.md
  README.md
  # DEVLOG.md 는 개인 기록 — gitignore 로 로컬 전용이라 골격 필수에서 제외.
  # CHECKLIST.md·SHARE.md 는 1.4.0 에 킷에서 뺐다(kit-install RETIRED_FILES) — 있어도 없어도 검사하지 않는다.
  # HISTORY.md 는 v0.6.0 부터 커밋 대상(버전 이력은 개발·신규 합류자도 알아야 하는 사실) → 골격 필수.
  HISTORY.md
  docs/SCHEDULE.md
  rules/behavior.md rules/boundaries.md
  rules/methodology/README.md rules/methodology/templates.md rules/methodology/indexing.md
  scripts/new-domain.sh scripts/build-index.sh scripts/check-project.sh
  docs/README.md docs/BACKLOG.md
  docs/PRD.md docs/glossary.md
  docs/REQ.md docs/INDEX.md
  docs/POL.md
  docs/screens/SCR-001.md
  docs/TC.md
)

# 표준·대규모에서만 — 작은 건에는 깔지 않는다(있으면 "채워야 할 것"으로 읽힌다)
if [ "$TRACK" != "lite" ]; then
  PATHS+=(
    docs/PRIVACY.md docs/RELEASE.md docs/personas.md
    docs/_labels.md docs/IA.md docs/flows/FLOW-001.md
    rules/ui.md rules/ux.md
  )
fi

# 저장소에 코드가 있을 때만 — 기획 전용 프로젝트에서는 죽은 자산이다
if [ "$CODE_LAYER" = "1" ]; then
  PATHS+=(rules/architecture.md rules/commands.md rules/domain.md)
fi
if [ "$LAYOUT_LOAD_FAIL" = 1 ]; then
  miss "구조 선언(.planning/kit.json 의 layout)을 읽지 못했다 — python3 와 scripts/kit_layout.py 를 확인한다"
elif [ "$LAYOUT_DECLARED" = 1 ] && [ "$DECL" = 0 ]; then
  miss "구조 선언이 계약에 맞지 않아 킷 표준 구조로 읽었다 — 고칠 곳:"
  for e in "${LAYOUT_ERRORS[@]}"; do printf '    · %s\n' "$e"; done
elif [ "$DECL" = 1 ]; then
  ok "구조 선언 — $LAYOUT_ORDER · 도메인 폴더 $LAYOUT_ROOT · 도메인 ${DOMAIN_CODES[*]:-없음}"
fi

for p in "${PATHS[@]}"; do
  if [ -e "$p" ] || [ -L "$p" ]; then ok "$p"
  elif [ "$DECL" = 1 ] && [ "${p#docs/}" != "$p" ] && alt=$(in_domain "$p"); then ok "$p — 도메인 폴더에 있음 ($alt)"
  else miss "$p"; fi
done

# ---- 설치된 팩의 골격 (팩이 없으면 검사 자체를 건너뛴다) ----
pack_installed() {  # $1 = 팩 이름, $2 = 대표 파일(구버전 폴백)
  if [ -f .planning/kit.json ] && grep -q "\"$1\"" .planning/kit.json 2>/dev/null; then return 0; fi
  [ -e "$2" ]
}

if pack_installed designspec rules/methodology/designspec.md; then
  DS_PATHS=(
    rules/methodology/designspec.md rules/methodology/change-management.md
    prototype/_template.designspec.html prototype/build-all.sh prototype/build-pdf.sh
    prototype/designspec-guide.md prototype/README.md
    scripts/release-cut.sh
    .claude/skills/release-cut/SKILL.md
    .claude/skills/designspec-version-update/SKILL.md
  )
  for p in "${DS_PATHS[@]}"; do
    if [ -e "$p" ]; then ok "$p"; else miss "$p  (designspec 팩 — 재설치: kit-install pack designspec .)"; fi
  done
else
  ok "designspec 팩 미설치 — 관련 골격 검사 건너뜀"
fi

if pack_installed spec-verify .claude/skills/spec-self-review/SKILL.md; then
  SV_PATHS=(
    .claude/skills/spec-self-review/SKILL.md
    .claude/skills/spec-verify-loop/SKILL.md
    .claude/workflows/spec-verify-loop.js
  )
  for p in "${SV_PATHS[@]}"; do
    if [ -e "$p" ]; then ok "$p"; else miss "$p  (spec-verify 팩 — 재설치: kit-install pack spec-verify .)"; fi
  done
else
  ok "spec-verify 팩 미설치 — 관련 골격 검사 건너뜀"
fi

section "2. 자동 로드 체인 (CLAUDE.md → behavior.md → methodology)"
grep -q '@rules/behavior.md'   CLAUDE.md && ok 'CLAUDE.md @rules/behavior.md'   || miss 'CLAUDE.md @rules/behavior.md 누락'
grep -q '@rules/boundaries.md' CLAUDE.md && ok 'CLAUDE.md @rules/boundaries.md' || miss 'CLAUDE.md @rules/boundaries.md 누락'
grep -q 'rules/methodology'    CLAUDE.md && ok 'CLAUDE.md → rules/methodology'  || miss 'CLAUDE.md → rules/methodology 누락'

section "3. 진입점 배치 (본체 CLAUDE.md · 선택 심링크 AGENTS.md)"
if [ -L CLAUDE.md ]; then
  miss 'CLAUDE.md 가 심링크 — 구버전 배치. CLAUDE.md 를 본체 파일로 전환하라'
elif [ ! -e AGENTS.md ]; then
  ok 'CLAUDE.md 본체 (AGENTS.md 없음 — Claude 전용, 정상)'
elif [ -L AGENTS.md ] && [ "$(readlink AGENTS.md)" = 'CLAUDE.md' ]; then
  ok 'CLAUDE.md 본체 + AGENTS.md -> CLAUDE.md (병용 구성)'
else
  miss 'AGENTS.md 가 CLAUDE.md 를 가리키지 않음 — `ln -sf CLAUDE.md AGENTS.md` 로 정리하라'
fi

section "4. methodology 내부 상호 링크"
grep -qF '[templates.md](./templates.md)' rules/methodology/README.md     && ok 'README → templates' || miss 'README → templates 끊김'
grep -qF '[README.md](./README.md)'       rules/methodology/templates.md  && ok 'templates → README' || miss 'templates → README 끊김'
grep -qF 'indexing.md'                    rules/methodology/README.md     && ok 'README → indexing' || miss 'README → indexing 끊김'
grep -qF 'designspec.md'                  rules/methodology/README.md     && ok 'README → designspec' || miss 'README → designspec 끊김'
grep -qF 'change-management.md'           rules/methodology/README.md     && ok 'README → change-management' || miss 'README → change-management 끊김'

section "5. (TODO) 플레이스홀더 잔여 — Phase 1 채움 진행 신호"
TODO_LINES=$(grep -rE '\(TODO' CLAUDE.md rules/ docs/ ROADMAP.md 2>/dev/null | wc -l | tr -d ' ')
TODO_FILES=$(grep -rlE '\(TODO' CLAUDE.md rules/ docs/ ROADMAP.md 2>/dev/null | wc -l | tr -d ' ')
if [ "$TODO_LINES" -gt 0 ]; then
  warn "TODO 잔여 — ${TODO_FILES}개 파일, ${TODO_LINES}개 줄 (Phase 1 진행 중이면 정상. 모두 채워지면 ✓ 로 바뀜)"
else
  ok 'TODO 잔여 없음 — Phase 1 완료 신호'
fi

# ============================================================
# 6. 인덱스 정합성 (rules/methodology/indexing.md 기반)
# ============================================================
# 본문 ID 추출 정규식:
#   - 단일 prefix: REQ-001 / POL-007 / SCR-013 / TC-022 / FLOW-001
#   - 도메인 prefix: REQ-AUTH-0001 / POL-PAY-0007
# 본문에서는 '### REQ-XXX' 헤더 또는 표 첫 칸에서 추출
# INDEX.md 에서는 '| REQ-XXX |' 형태에서 추출
section "6. 인덱스 정합성"

# ID 문법 — 구조 선언의 id.order 를 따른다.
#   type-first  (킷 표준): REQ-001 · REQ-AUTH-0001 · REQ-AUTH-LOGIN-0001
#   domain-first (선언 시): STR-REQ-001 · STR-REQ-AUTH-0001
#     — 번호 뒤에 `-숫자` 가 이어지면 ID 가 아니다(`KYC-REQ-MERGE-2026-11-17` 같은 파일명) → drop_nonid 가 버린다.
#     — 앞 접두사 없는 `REQ-001` 은 외부 원본 번호이거나 옛 ID 라 세지 않는다.
if [ "$LAYOUT_ORDER" = domain-first ]; then
  idre() { printf '[A-Z][A-Z0-9]{0,7}-%s(-[A-Z][A-Z0-9]{0,5})?-[0-9]{3,4}(-[0-9]+)?' "$1"; }
  drop_nonid() { grep -vE -- '-[0-9]{3,4}-[0-9]+$' || true; }
  id_type() { local r="${1#*-}"; printf '%s' "${r%%-*}"; }
  REQ_HEAD_RE='^### [A-Z][A-Z0-9]*-REQ-'
  ID_FMT_HINT='{DOMAIN}-REQ-### 또는 {DOMAIN}-REQ-{AREA}-####'
else
  idre() { printf '%s-([A-Z][A-Z0-9]{0,5}-){0,2}[0-9]{3,4}' "$1"; }
  drop_nonid() { cat; }
  id_type() { printf '%s' "${1%%-*}"; }
  REQ_HEAD_RE='^### REQ-'
  ID_FMT_HINT='REQ-### 또는 REQ-{DOMAIN}-####'
fi

# 임시 작업 파일 (mktemp 없는 환경 대비 변수로 캡쳐)
extract_ids() {
  # $1: 정규식 prefix(REQ|POL|SCR|TC|FLOW), $2..: 파일들
  # 본문에서 ### 헤더 형식의 ID 만 단일 진실로 인정 (표는 사람 요약용)
  local prefix="$1"; shift
  strip_code_blocks "$@" \
    | grep -hoE "^### $(idre "$prefix")" \
    | sed 's/^### //' \
    | drop_nonid \
    | sort -u
}

# INDEX.md 등에서는 표 첫 칸의 ID 가 단일 진실
extract_index_ids() {
  local prefix="$1"; shift
  strip_code_blocks "$@" \
    | grep -hoE "^\| $(idre "$prefix") " \
    | grep -oE "$(idre "$prefix")" \
    | drop_nonid \
    | sort -u
}

# 모든 ID 위치 (표 첫 칸 + ### 헤더) — 추적 끊김 검사용
extract_all_ids() {
  local prefix="$1"; shift
  strip_code_blocks "$@" \
    | grep -hoE "$(idre "$prefix")" \
    | drop_nonid \
    | sort -u
}

# 코드블록 ``` ... ``` 안의 내용을 제거 (예시 ID 가 검사에 잡히지 않도록)
strip_code_blocks() {
  awk 'BEGIN{inblock=0} /^```/{inblock=!inblock; next} !inblock{print}' "$@" 2>/dev/null
}

# 6-1. 본문 REQ 와 INDEX.md REQ 집합 비교
if [ "$DECL" = 1 ]; then
  # 선언된 구조 — 도메인 폴더에 INDEX.md 가 있으면 그 도메인은 자기 INDEX 와 맞춘다.
  # 자기 INDEX 가 없는 도메인과 루트 docs/REQ.md 는 루트 docs/INDEX.md 와 맞춘다.
  ALL_REQ_FILES=()
  [ -f docs/REQ.md ] && ALL_REQ_FILES+=(docs/REQ.md)
  while IFS= read -r f; do
    [ -n "$f" ] && [ "$(basename "$f")" != "_template.md" ] && ALL_REQ_FILES+=("$f")
  done < <(domain_find 'REQ*.md')
  BODY_REQ=""
  [ ${#ALL_REQ_FILES[@]} -gt 0 ] && BODY_REQ=$(extract_ids REQ "${ALL_REQ_FILES[@]}" 2>/dev/null)

  ROOT_GROUP=()
  [ -f docs/REQ.md ] && ROOT_GROUP+=(docs/REQ.md)
  SYNC_N=0
  for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do
    DFILES=()
    while IFS= read -r f; do
      [ -n "$f" ] && [ "$(basename "$f")" != "_template.md" ] && DFILES+=("$f")
    done < <(find "$d" -name 'REQ*.md' 2>/dev/null | sort | not_ref_only)
    [ ${#DFILES[@]} -eq 0 ] && continue
    if [ ! -f "$d/INDEX.md" ]; then ROOT_GROUP+=("${DFILES[@]}"); continue; fi
    SYNC_N=$((SYNC_N+1))
    D_BODY=$(extract_ids REQ "${DFILES[@]}" 2>/dev/null)
    D_INDEX=$(extract_index_ids REQ "$d/INDEX.md" 2>/dev/null)
    D_MI=$(comm -23 <(echo "$D_BODY") <(echo "$D_INDEX") | grep -v '^$' || true)
    D_MB=$(comm -13 <(echo "$D_BODY") <(echo "$D_INDEX") | grep -v '^$' || true)
    if [ -z "$D_MI" ] && [ -z "$D_MB" ]; then
      ok "REQ 본문 ↔ $d/INDEX.md 동기화"
    else
      [ -n "$D_MI" ] && miss "$d/INDEX.md 에 누락된 REQ ID: $(echo $D_MI | tr '\n' ' ')"
      [ -n "$D_MB" ] && miss "본문에 없는데 $d/INDEX.md 에만 있는 REQ ID: $(echo $D_MB | tr '\n' ' ')"
    fi
  done
  if [ -f docs/INDEX.md ]; then
    R_BODY=""
    [ ${#ROOT_GROUP[@]} -gt 0 ] && R_BODY=$(extract_ids REQ "${ROOT_GROUP[@]}" 2>/dev/null)
    R_INDEX=$(extract_index_ids REQ docs/INDEX.md 2>/dev/null)
    R_MI=$(comm -23 <(echo "$R_BODY") <(echo "$R_INDEX") | grep -v '^$' || true)
    # 루트 INDEX 가 도메인 요건을 함께 싣는 것은 허용한다 — 어느 본문에도 없는 ID 만 잡는다
    R_MB=$(comm -13 <(echo "$BODY_REQ") <(echo "$R_INDEX") | grep -v '^$' || true)
    if [ -z "$R_MI" ] && [ -z "$R_MB" ]; then
      [ -n "$R_BODY$R_INDEX" ] && ok 'REQ 본문 ↔ docs/INDEX.md 동기화'
    else
      [ -n "$R_MI" ] && miss "docs/INDEX.md 에 누락된 REQ ID: $(echo $R_MI | tr '\n' ' ')"
      [ -n "$R_MB" ] && miss "본문에 없는데 docs/INDEX.md 에만 있는 REQ ID: $(echo $R_MB | tr '\n' ' ')"
    fi
  elif [ ${#ROOT_GROUP[@]} -gt 0 ] && [ -n "$(extract_ids REQ "${ROOT_GROUP[@]}" 2>/dev/null)" ]; then
    warn "INDEX.md 가 없는 요건 본문: ${ROOT_GROUP[*]} — 동기화 검사 스킵"
  fi
  [ "$SYNC_N" -eq 0 ] && [ ! -f docs/INDEX.md ] && warn 'REQ.md 또는 INDEX.md 누락 — 동기화 검사 스킵'
elif [ -f docs/REQ.md ] && [ -f docs/INDEX.md ]; then
  # 본문 ID 는 ### 헤더에서만 추출 (표는 사람용 요약, 단일 진실은 헤더)
  REQ_BODY_FILES=(docs/REQ.md)
  while IFS= read -r f; do
    [ -n "$f" ] && [ "$(basename "$f")" != "_template.md" ] && REQ_BODY_FILES+=("$f")
  done < <(find docs/domains -name 'REQ*.md' 2>/dev/null)

  BODY_REQ=$(extract_ids REQ "${REQ_BODY_FILES[@]}" 2>/dev/null)
  INDEX_REQ=$(extract_index_ids REQ docs/INDEX.md 2>/dev/null)

  # 본문에 있는데 인덱스에 없는 ID
  MISSING_IN_INDEX=$(comm -23 <(echo "$BODY_REQ") <(echo "$INDEX_REQ") | grep -v '^$' || true)
  # 인덱스에 있는데 본문에 없는 ID
  MISSING_IN_BODY=$(comm -13 <(echo "$BODY_REQ") <(echo "$INDEX_REQ") | grep -v '^$' || true)

  if [ -z "$MISSING_IN_INDEX" ] && [ -z "$MISSING_IN_BODY" ]; then
    ok 'REQ 본문 ↔ INDEX.md 동기화'
  else
    [ -n "$MISSING_IN_INDEX" ] && miss "INDEX.md 에 누락된 REQ ID: $(echo $MISSING_IN_INDEX | tr '\n' ' ')"
    [ -n "$MISSING_IN_BODY" ]  && miss "본문에 없는데 INDEX.md 에만 있는 REQ ID: $(echo $MISSING_IN_BODY | tr '\n' ' ')"
  fi
else
  warn 'REQ.md 또는 INDEX.md 누락 — 동기화 검사 스킵'
fi

# 6-2. 중복 ID — ### 헤더가 같은 ID 로 두 번 이상 (단일 진실 위반)
check_duplicates() {
  local prefix="$1"; shift
  local files=("$@")
  local dups
  dups=$(strip_code_blocks "${files[@]}" \
    | grep -hoE "^### $(idre "$prefix")" \
    | sed 's/^### //' \
    | drop_nonid \
    | sort | uniq -d)
  if [ -n "$dups" ]; then
    miss "$prefix 중복 ID: $(echo $dups | tr '\n' ' ')"
  else
    ok "$prefix 중복 ID 없음"
  fi
}

if [ "$DECL" = 1 ]; then
  # 선언된 구조 — 루트 파일은 있을 때만 넣는다(도메인 문서로 보내는 이동 안내일 수 있다).
  # 화면 파일명은 ID 순서를 따른다: SCR-001.md / STR-SCR-001.md
  REQ_FILES=(${ALL_REQ_FILES[@]+"${ALL_REQ_FILES[@]}"})
  POL_FILES=(); [ -f docs/POL.md ] && POL_FILES+=(docs/POL.md)
  while IFS= read -r f; do [ -n "$f" ] && POL_FILES+=("$f"); done < <(domain_find 'POL*.md')
  SCR_FILES=()
  [ -d docs/screens ] && while IFS= read -r f; do SCR_FILES+=("$f"); done < <(find docs/screens \( -name 'SCR*.md' -o -name '*-SCR-*.md' \) 2>/dev/null | sort | not_ref_only)
  while IFS= read -r f; do [ -n "$f" ] && SCR_FILES+=("$f"); done < <(domain_find 'SCR*.md' '*-SCR-*.md')
  TC_FILES=(); [ -f docs/TC.md ] && TC_FILES+=(docs/TC.md)
  while IFS= read -r f; do [ -n "$f" ] && TC_FILES+=("$f"); done < <(domain_find 'TC*.md')
  for t in REQ POL SCR TC; do
    eval "n=\${#${t}_FILES[@]}"
    if [ "$n" -gt 0 ]; then eval "check_duplicates $t \"\${${t}_FILES[@]}\""; else warn "$t 파일 없음"; fi
  done
  # 아래 검사들이 빈 배열로 awk·grep 을 부르지 않게 한다
  [ ${#REQ_FILES[@]} -eq 0 ] && REQ_FILES=(/dev/null)
  [ ${#POL_FILES[@]} -eq 0 ] && POL_FILES=(/dev/null)
  [ ${#TC_FILES[@]} -eq 0 ]  && TC_FILES=(/dev/null)
else
REQ_FILES=(docs/REQ.md)
[ -d docs/domains ] && while IFS= read -r f; do
  [ -n "$f" ] && [ "$(basename "$f")" != "_template.md" ] && REQ_FILES+=("$f")
done < <(find docs/domains -name 'REQ*.md' 2>/dev/null)
check_duplicates REQ "${REQ_FILES[@]}"

POL_FILES=(docs/POL.md)
[ -d docs/domains ] && while IFS= read -r f; do POL_FILES+=("$f"); done < <(find docs/domains -name 'POL*.md' 2>/dev/null)
check_duplicates POL "${POL_FILES[@]}"

SCR_FILES=()
[ -d docs/screens ] && while IFS= read -r f; do SCR_FILES+=("$f"); done < <(find docs/screens -name 'SCR*.md' 2>/dev/null)
[ -d docs/domains ] && while IFS= read -r f; do SCR_FILES+=("$f"); done < <(find docs/domains -name 'SCR*.md' 2>/dev/null)
if [ ${#SCR_FILES[@]} -gt 0 ]; then check_duplicates SCR "${SCR_FILES[@]}"; else warn 'SCR 파일 없음'; fi

TC_FILES=(docs/TC.md)
[ -d docs/domains ] && while IFS= read -r f; do TC_FILES+=("$f"); done < <(find docs/domains -name 'TC*.md' 2>/dev/null)
check_duplicates TC "${TC_FILES[@]}"
fi

# 6-3. ID 포맷 (예외: 임시·잘못된 prefix 검출)
# 허용되지 않는 패턴 예: REQ-TEMP-1, REQ-abc-001(소문자), REQ-01(자릿수 부족)
# 코드블록은 예시 ID 가 들어 있을 수 있어 제외
if [ "$LAYOUT_ORDER" = domain-first ]; then
BAD_FMT=$(strip_code_blocks "${REQ_FILES[@]}" "${POL_FILES[@]}" ${SCR_FILES[@]+"${SCR_FILES[@]}"} "${TC_FILES[@]}" 2>/dev/null \
  | grep -hoE '\b[A-Z][A-Z0-9]{0,7}-(REQ|POL|SCR|TC|FLOW)-[A-Za-z0-9_-]+' \
  | grep -vE '^[A-Z][A-Z0-9]{0,7}-(REQ|POL|SCR|TC|FLOW)(-[A-Z][A-Z0-9]{1,5})?-[0-9]{3,4}$' \
  | grep -vE -- '-[0-9]{3,4}(-[0-9]+)+$' \
  | grep -vE -- '-###$' \
  | sort -u || true)
else
BAD_FMT=$(strip_code_blocks "${REQ_FILES[@]}" "${POL_FILES[@]}" ${SCR_FILES[@]+"${SCR_FILES[@]}"} "${TC_FILES[@]}" 2>/dev/null \
  | grep -hoE '\b(REQ|POL|SCR|TC|FLOW)-[A-Za-z0-9_-]+' \
  | grep -vE '^(REQ|POL|SCR|TC|FLOW)-([A-Z][A-Z0-9]{1,5}-){0,2}[0-9]{3,4}$' \
  | grep -vE '^(REQ|POL|SCR|TC|FLOW)-###$' \
  | sort -u || true)
fi
if [ -n "$BAD_FMT" ]; then
  warn "ID 포맷 규칙 위반 의심: $(echo $BAD_FMT | tr '\n' ' ') ($ID_FMT_HINT)"
else
  ok 'ID 포맷 규칙 통과'
fi

# 6-4. 추적 끊김 (TC → REQ)
# TC.md 의 '대상 REQ' 컬럼에 적힌 REQ ID 가 본문에 실제로 존재하는지
if [ -f docs/TC.md ] || { [ "$DECL" = 1 ] && [ "${TC_FILES[0]}" != /dev/null ]; }; then
  TC_REFS=$(strip_code_blocks "${TC_FILES[@]}" \
    | grep -hoE "$(idre REQ)" \
    | drop_nonid \
    | sort -u)
  BODY_REQ_SET=${BODY_REQ:-$(extract_ids REQ "${REQ_FILES[@]}" 2>/dev/null)}
  ORPHANS=$(comm -23 <(echo "$TC_REFS") <(echo "$BODY_REQ_SET") | grep -v '^$' | grep -v '^REQ-###$' || true)
  if [ -z "$ORPHANS" ]; then
    ok 'TC → REQ 추적 끊김 없음'
  else
    miss "TC 가 가리키는 미존재 REQ: $(echo $ORPHANS | tr '\n' ' ')"
  fi
fi

# 6-5. REQ → TC 누락 (모든 REQ 는 최소 1개 TC 와 연결되어야 함)
if [ -n "${BODY_REQ:-}" ]; then
  MISSING_TC=""
  for rid in $BODY_REQ; do
    # 예시(REQ-###) 무시
    [ "$rid" = "REQ-###" ] && continue
    if ! grep -q "$rid" "${TC_FILES[@]}" 2>/dev/null; then
      MISSING_TC="$MISSING_TC $rid"
    fi
  done
  if [ -z "$MISSING_TC" ]; then
    ok 'REQ → TC 연결 누락 없음'
  else
    warn "TC 연결이 없는 REQ:$MISSING_TC (마감 전 채움)"
  fi
fi

# ============================================================
# 6.5. 수용 기준 문형 (rules/methodology/templates.md ★ 수용 기준 문형)
#    요건 본문의 `- 수용:` 줄이 정해진 문형을 지키는지 본다. **경고만 낸다**(실패 아님) —
#    문형이 안 맞는 요건 하나로 마감을 막을 일은 아니지만, 보이지 않으면 영원히 안 고쳐진다.
#    문형: `[조건]인 경우, 시스템은 [동작]해야 한다.` / `[선행조건]이면, 시스템은 …`
#    이 검사가 있는 이유: '빠르게·자연스럽게' 같은 말을 사람이 눈으로 잡아내던 일을 기계로 내린다.
# ============================================================
section "6.5. 수용 기준 문형"

REQ_BODIES=()
[ -f docs/REQ.md ] && REQ_BODIES+=(docs/REQ.md)
while IFS= read -r f; do [ -n "$f" ] && REQ_BODIES+=("$f"); done < <(domain_find 'REQ.md' | sort)

if [ ${#REQ_BODIES[@]} -eq 0 ]; then
  warn "요건 본문 파일이 없다 — 검사 생략"
else
  # 한 번만 훑는다. 세부는 DETAIL 행으로, 집계는 마지막 SUM 행으로 내보낸다.
  AC_OUT=$(awk -v hre="$REQ_HEAD_RE" '
    BEGIN { item=""; has=0; noac=""; bad=0; vague=0; incode=0
            split("빠르게 신속하게 자연스럽게 직관적으로 적절히 적당히 원활하게 안정적으로 쾌적하게 유연하게 최대한", V, " ") }
    /^```/ { incode = !incode; next }
    incode { next }
    $0 ~ hre { if (item != "" && has == 0) noac = noac " " item; item = $2; has = 0; next }
    /^- *수용:/ {
      has = 1; line = $0
      if (index(line, "시스템은") == 0 || index(line, "야 한다") == 0 || index(line, ", ") == 0) {
        bad++; printf "DETAIL|문형 %s: %s\n", item, substr(line, 1, 72)
      }
      for (i in V) if (index(line, V[i]) > 0) {
        vague++; printf "DETAIL|정량 %s: \"%s\" — 수치로 바꾼다(모르면 (TODO 임계값))\n", item, V[i]; break
      }
      next
    }
    END { if (item != "" && has == 0) noac = noac " " item; printf "SUM|%d|%d|%s\n", bad, vague, noac }
  ' "${REQ_BODIES[@]}")

  printf '%s\n' "$AC_OUT" | grep '^DETAIL|' | sed 's/^DETAIL|/    · /' || true

  AC_SUM=$(printf '%s\n' "$AC_OUT" | grep '^SUM|' | tail -1)
  AC_BAD=$(printf '%s' "$AC_SUM" | cut -d'|' -f2)
  AC_VAGUE=$(printf '%s' "$AC_SUM" | cut -d'|' -f3)
  AC_NOAC=$(printf '%s' "$AC_SUM" | cut -d'|' -f4-)

  if [ -n "${AC_NOAC// /}" ]; then
    warn "수용 기준(\`- 수용:\`)이 없는 요건:$AC_NOAC"
  else
    ok "모든 요건에 수용 기준 있음"
  fi
  if [ "${AC_BAD:-0}" -gt 0 ]; then
    warn "문형 이탈 $AC_BAD건 — \`[조건]인 경우, 시스템은 [동작]해야 한다.\` (templates.md ★ 수용 기준 문형)"
  else
    ok "수용 기준 문형 준수"
  fi
  if [ "${AC_VAGUE:-0}" -gt 0 ]; then
    warn "정량화되지 않은 표현 $AC_VAGUE건 — 수치로 바꾼다"
  else
    ok "정량화되지 않은 표현 없음"
  fi
fi

# ============================================================
# 6.9. 지목한 대상이 실재하나 · 채울 자리가 얼마나 남았나
#
# 실사용에서 나온 결함: POL 이 "시스템 메일 ① 본문 안내 문구를 삭제한다"고 지시하는데,
# 그 문안이 사는 문서가 **없었다**. 지시는 있는데 대조할 대상이 없으니 반영됐는지 확인할 방법이
# 없고, 검토도 그 구멍을 못 본다. 지시가 대상을 지목하고 있으면 최소한 그 대상이 실재하는지는
# 기계가 볼 수 있다 — 아래 6.9-1 이 그것이다.
#
# 지목 자체가 없는 경우(위 사례의 원래 상태)는 기계가 잡지 못한다. 그건 문형으로 막는다:
# `rules/methodology/templates.md` ★ 지시 문형 — 지시에는 대상 문서를 함께 적는다.
# ============================================================
section "6.9. 지목한 대상 · 채울 자리"

# 6.9-1. 끊긴 문서 지목 — 본문이 가리키는 .md 가 실재하나 (앵커는 무시하고 파일만 본다)
LINK_BAD=""
LINK_N=0
LINK_SEEN=""
SCAN_ROOTS="docs"
[ -f ROADMAP.md ] && SCAN_ROOTS="$SCAN_ROOTS ROADMAP.md"

# 안 깐 팩이 소유한 문서는 '없는 게 정상'이다 — 그 팩을 깔면 §1 이 존재를 본다.
# 여기서 실패로 올리면 core 만 쓰는 프로젝트가 늘 빨간불이 된다(§1 이 같은 이유로 팩을 갈라 본 것과 같은 판단).
LINK_EXEMPT=""
pack_installed decision-log docs/DECISIONS.md || LINK_EXEMPT="$LINK_EXEMPT|DECISIONS.md|"
pack_installed spec-verify  docs/REVIEW.md    || LINK_EXEMPT="$LINK_EXEMPT|REVIEW.md|"
while IFS= read -r hit; do
  f="${hit%%:*}"
  tgt="${hit#*:}"; tgt="${tgt#](}"; tgt="${tgt%)}"
  case "$tgt" in http*|mailto:*|\#*|"") continue ;; esac
  case "$tgt" in *.md|*.md\#*) ;; *) continue ;; esac
  path="${tgt%%#*}"
  case "$LINK_EXEMPT" in *"|$(basename "$path")|"*) continue ;; esac
  key="$f>$path"
  case "$LINK_SEEN" in *"|$key|"*) continue ;; esac
  LINK_SEEN="$LINK_SEEN|$key|"
  [ -e "$(dirname "$f")/$path" ] && continue
  LINK_N=$((LINK_N+1))
  [ "$LINK_N" -le 8 ] && LINK_BAD="$LINK_BAD
    · $f → $path (없음)"
done < <(grep -rHoE '\]\([^)]+\)' $SCAN_ROOTS 2>/dev/null || true)

if [ "$LINK_N" -eq 0 ]; then
  ok "본문이 지목한 문서 전부 실재"
else
  miss "실재하지 않는 문서를 지목한 곳 $LINK_N 건 — 지시의 대조 대상이 없다$LINK_BAD"
  [ "$LINK_N" -gt 8 ] && printf '    · … 외 %d건\n' "$((LINK_N-8))"
fi

# 6.9-2. 채울 자리 표식 — '아직 안 정해짐'을 스스로 선언한 자리. 진행 중이면 정상이므로 경고만.
#        손으로 세어 목록을 유지하면(POL 하단의 '마감 전 점검' 줄처럼) 반드시 어긋난다. 여기서 센다.
# 대괄호 형태로 적는다 — `\(` 는 grep -E 에서는 통하지만 awk 가 경고를 뱉는다(§6.9-3 이 awk 다).
PEND_RE='[(]협의 필요[)]|[(]협의중[)]|작성 대기|문구 미정|[(]미확인[)]|TBD'
# 인라인 코드(`(협의 필요)`) 안의 표식은 **그 표식을 말하는 문장**이지 미정 자리가 아니다.
# (안내 문서의 "해당 문서의 `(협의 필요)` 를 제거한다" 같은 줄) — 세기 전에 코드 스팬을 걷어낸다.
PEND_N=0
PEND_TOP=""
while IFS= read -r f; do
  n=$(sed 's/`[^`]*`//g' "$f" | grep -oE "$PEND_RE" 2>/dev/null | wc -l | tr -d ' ')
  [ "${n:-0}" -eq 0 ] && continue
  PEND_N=$((PEND_N + n))
  PEND_TOP="$PEND_TOP$n $f
"
done < <(find docs -name '*.md' 2>/dev/null | sort)

if [ "${PEND_N:-0}" -eq 0 ]; then
  ok "채울 자리 표식 없음"
else
  warn "채울 자리 표식 ${PEND_N}건 — 진행 중이면 정상이나, 마감 전에는 0 이어야 한다"
  printf '%s' "$PEND_TOP" | sort -rn | head -5 | sed 's/^/    · /'
fi

# 6.9-3. 확정했는데 채울 자리가 남은 요건 — 이건 진행 상태가 아니라 모순이다.
#        approved 는 "이대로 넘어간다"는 뜻인데 본문에 미정이 남아 있으면 그 확정이 거짓이 된다.
if [ ${#REQ_BODIES[@]} -gt 0 ]; then
  APPROVED_PEND=$(awk -v re="$PEND_RE" -v hre="$REQ_HEAD_RE" '
    function flush() { if (item != "" && st == "approved" && hit > 0) printf " %s(%d)", item, hit }
    /^```/ { incode = !incode; next }
    incode { next }
    $0 ~ hre { flush(); item = $2; st = ""; hit = 0; next }
    item == "" { next }
    /^- *status:/ { if ($0 ~ /status:[ ]*approved/) st = "approved"; next }
    { line = $0; gsub(/`[^`]*`/, "", line); if (line ~ re) hit++ }
    END { flush() }
  ' "${REQ_BODIES[@]}")
  if [ -n "${APPROVED_PEND// /}" ]; then
    miss "확정(approved)됐는데 미정이 남은 요건:$APPROVED_PEND — 확정을 내리거나 미정을 채운다"
  else
    ok "확정된 요건에 미정 없음"
  fi
fi

# ============================================================
# 6.10. 미뤄 둔 일 (docs/BACKLOG.md)
#   "이건 나중에"가 없던 일이 되지 않게 하는 자리. 여기서 보는 것은 딱 둘이다.
#     · 꺼낼 신호가 있나 — 없으면 그 줄은 영원히 안 꺼내진다(할 일이 아니라 바람이다).
#     · 너무 오래 열려 있지 않나 — 오래된 건 잊힌 게 아니라 **막혀 있는 것**이고, 그건 다른 처리가 필요하다.
#   무엇을 미룰지는 판단이라 검사하지 않는다. 꺼낼 수 있는 형태인지만 본다.
# ============================================================
BACKLOG_FILES=()
[ -f docs/BACKLOG.md ] && BACKLOG_FILES+=(docs/BACKLOG.md)
if [ "$DECL" = 1 ]; then
  for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do [ -f "$d/BACKLOG.md" ] && BACKLOG_FILES+=("$d/BACKLOG.md"); done
fi
[ ${#BACKLOG_FILES[@]} -gt 0 ] && section "6.10. 미뤄 둔 일 (BACKLOG)"
for BL_FILE in ${BACKLOG_FILES[@]+"${BACKLOG_FILES[@]}"}; do
  # 도메인별 BACKLOG 가 있으면 어느 파일 얘기인지 앞에 붙인다. 루트 하나뿐이면 종전 출력 그대로.
  BL_TAG=""; [ "$BL_FILE" != docs/BACKLOG.md ] && BL_TAG="[${BL_FILE#docs/}] "
  BL_OUT=$(awk -v today="$(date +%Y-%m-%d)" '
    function days(s,   y,m,d,a) { split(s, a, "-"); y=a[1]+0; m=a[2]+0; d=a[3]+0
                                  if (m < 3) { y--; m += 12 }
                                  return int(365.25*y) + int(30.6001*(m+1)) + d }
    BEGIN { open=0; nosig=""; badsig=""; noreason=""; stale=""; T=days(today) }
    /^## 닫은 항목/ { closed=1 }
    /^## 열린 항목/ { closed=0; next }
    closed { next }
    /^\| *BL-/ {
      n=split($0, c, "|")
      id=c[2]; what=c[3]; why=c[4]; sig=c[5]; when=c[6]; reg=c[7]
      gsub(/^ +| +$/, "", id); gsub(/^ +| +$/, "", why)
      gsub(/^ +| +$/, "", sig); gsub(/^ +| +$/, "", reg)
      open++
      if (sig == "") nosig = nosig " " id
      else if (sig !~ /^(게이트:G[123]|검토|버전:.+|수신:.+|조건:.+)$/) badsig = badsig " " id "(" sig ")"
      if (why == "") noreason = noreason " " id
      if (reg ~ /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/ && T - days(reg) > 90) stale = stale " " id
    }
    END { printf "%d|%s|%s|%s|%s\n", open, nosig, badsig, noreason, stale }
  ' "$BL_FILE")

  BL_OPEN=$(printf '%s' "$BL_OUT" | cut -d'|' -f1)
  BL_NOSIG=$(printf '%s' "$BL_OUT" | cut -d'|' -f2)
  BL_BADSIG=$(printf '%s' "$BL_OUT" | cut -d'|' -f3)
  BL_NOWHY=$(printf '%s' "$BL_OUT" | cut -d'|' -f4)
  BL_STALE=$(printf '%s' "$BL_OUT" | cut -d'|' -f5)

  if [ "${BL_OPEN:-0}" -eq 0 ]; then
    ok "${BL_TAG}미뤄 둔 일 없음"
  else
    ok "${BL_TAG}미뤄 둔 일 ${BL_OPEN}건 (열린 항목)"
  fi
  if [ -n "${BL_NOSIG// /}" ]; then
    miss "${BL_TAG}꺼낼 신호가 없는 항목:$BL_NOSIG — 신호 없는 줄은 영원히 안 꺼내진다(BACKLOG.md '신호' 표)"
  fi
  if [ -n "${BL_BADSIG// /}" ]; then
    miss "${BL_TAG}신호 어휘 밖:$BL_BADSIG — 게이트:G1|G2|G3 · 검토 · 버전:{키} · 수신:{무엇} · 조건:{서술} 중 하나"
  fi
  if [ -n "${BL_NOWHY// /}" ]; then
    miss "${BL_TAG}'왜 지금 안 하나'가 빈 항목:$BL_NOWHY — 이유 없는 항목은 다음 사람이 판단할 수 없다"
  fi
  if [ -n "${BL_STALE// /}" ]; then
    warn "${BL_TAG}90일 넘게 열린 항목:$BL_STALE — 잊힌 게 아니라 막혀 있는 것이다. 꺼내거나, 안 하기로 하고 닫는다"
  fi
done

section "7. 프로젝트별 1초 검증"
# 본 프로젝트의 빌드·테스트 명령을 여기에 추가한다. 예시:
#   - npm test  /  pytest -q  /  go test ./...
#   - cargo test  /  swift test --package-path Core
# 그리고 외부 통신 0건 가드(TC-103)도 함께. 채워지면 위 warn 을 ok 로 바꾼다.
if [ "$CODE_LAYER" = "1" ]; then
  warn '아직 미정 — `rules/commands.md` 에 빌드·테스트 명령 채우고 이 섹션에 호출 추가'
else
  ok "기획 전용 프로젝트 — 빌드·테스트 검증 대상 없음"
fi

# ============================================================
# 8. 화면설계서(designspec) 버전 정합 — 형상 관리 가드 (절차 B)
#    rules/methodology/change-management.md / scripts/release-cut.sh 와 짝.
#    - 버전 라벨 정합: 라이브 커버 버전과 다른 버전이 푸터에 섞여 있지 않나(블랭킷 치환 누락/과다)
#    - .baseline 무결성: .baseline 소스 == 자기 커버 버전 동결 스냅샷(_vX.Y.html) md5 일치
#    실제 designspec 이 없으면(_template 만 있는 킷 초기 상태) 통째로 스킵.
# ============================================================
md5of() { md5 -q "$1" 2>/dev/null || md5sum "$1" | awk '{print $1}'; }
DS_LIVE=()
while IFS= read -r f; do DS_LIVE+=("$f"); done < <(
  find prototype -name '*.designspec.html' ! -path '*/.baseline/*' ! -name '_template.designspec.html' 2>/dev/null | sort)

if [ ${#DS_LIVE[@]} -gt 0 ]; then
  section "8. 화면설계서 버전 정합 (형상 관리)"
  for live in "${DS_LIVE[@]}"; do
    base="$(basename "$live")"; dir="$(dirname "$live")"
    label="${base%% *}"   # 예: [USER]
    cover_ver=$(grep -oE '<b>Version\.</b> v[0-9]+\.[0-9]+' "$live" | grep -oE 'v[0-9]+\.[0-9]+' | head -1)
    if [ -z "$cover_ver" ]; then warn "$base — 커버 버전(<b>Version.</b> vX.Y) 미검출"; continue; fi

    # 8-1. 푸터 버전 라벨이 커버와 일치하나 (status 칩 `vX · 개정` 은 형식이 달라 무관)
    other=$(grep -oE '화면설계서 v[0-9]+\.[0-9]+ ' "$live" | grep -oE 'v[0-9]+\.[0-9]+' | sort -u | grep -vx "$cover_ver" || true)
    if [ -z "$other" ]; then
      ok "$base — 버전 라벨 정합 ($cover_ver, 푸터 일치)"
    else
      miss "$base — 푸터에 커버($cover_ver)와 다른 버전 라벨: $(echo $other | tr '\n' ' ') (블랭킷 치환 누락/과다 의심)"
    fi

    # 8-2. .baseline 무결성 — baseline 소스가 자기 커버 버전 동결본과 일치하나
    bfile="$dir/../.baseline/$base"
    if [ -f "$bfile" ]; then
      bver=$(grep -oE '<b>Version\.</b> v[0-9]+\.[0-9]+' "$bfile" | grep -oE 'v[0-9]+\.[0-9]+' | head -1)
      frozen="$dir/${base%.designspec.html}_${bver}.html"
      if [ -n "$bver" ] && [ -f "$frozen" ]; then
        if [ "$(md5of "$bfile")" = "$(md5of "$frozen")" ]; then
          ok "$label .baseline 무결 ($bver 동결본과 md5 일치)"
        else
          miss "$label .baseline 가 $bver 동결본과 불일치(stale) — release-cut.sh 로 복구"
        fi
      else
        warn "$label .baseline 버전($bver) 동결본 없음 — 비교 스킵"
      fi
    else
      warn "$label .baseline 소스 없음 — 배포 후 release-cut.sh 가 생성"
    fi
  done
fi

# ============================================================
# 일정 누출 검사 — SCHEDULE.md 단일 진실 가드
#    rules/methodology/templates.md ② SCHEDULE 와 짝.
#    절대 일자는 docs/SCHEDULE.md 에만 있어야 한다. 다른 문서는 마일스톤 키로만 부른다.
#    → '오픈·출시·런칭·개소식' 같은 일정 단어 옆에 날짜가 붙어 있으면 사본이 생긴 것이다.
#    결정 근거 일자('2026-07-31 확정·DEC-008')·회의일·폐기일은 '일어난 일의 기록'이라 대상이 아니다.
#    warn 으로만 알린다 — 기존 프로젝트가 한 번에 red 가 되지 않게(전환은 점진적으로).
# ============================================================
echo "일정 누출 (SCHEDULE 단일 진실 가드)"
# 선언된 구조에서는 도메인마다 SCHEDULE.md 를 둘 수 있다 — 그 도메인의 일자 단일 진실이다.
SCHED_ALT=""
[ "$DECL" = 1 ] && [ ! -f docs/SCHEDULE.md ] && SCHED_ALT=$(in_domain docs/SCHEDULE.md || true)
if [ -n "$SCHED_ALT" ]; then
  ok "도메인 SCHEDULE.md 존재 (도메인별 일자 단일 진실 — $SCHED_ALT 등)"
elif [ ! -f docs/SCHEDULE.md ]; then
  warn "docs/SCHEDULE.md 없음 — 일정의 단일 진실 미설정(templates.md ② SCHEDULE)"
else
  ok "docs/SCHEDULE.md 존재 (일자 단일 진실)"
fi
# 도메인 폴더 안의 같은 성격 문서와 참조 전용 경로는 루트의 것과 똑같이 제외한다
leak_exempt() {  # $1 = 파일 경로
  [ "$DECL" = 1 ] || return 1
  local d r
  for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do
    case "$1" in
      "$d"/SCHEDULE.md|"$d"/DECISIONS.md|"$d"/RELEASE.md|"$d"/PRIVACY.md|"$d"/REVIEW.md|"$d"/UX-REVIEW.md) return 0 ;;
      "$d"/meetings/*|"$d"/_archive/*) return 0 ;;
    esac
  done
  for r in ${REF_ONLY[@]+"${REF_ONLY[@]}"}; do
    case "$1" in "$r"/*) return 0 ;; esac
  done
  return 1
}
# 검사 제외: SCHEDULE 자신 · 기록물 성격 문서 · 회의록 원본
LEAK_TOTAL=0; LEAK_FILES=""
while IFS= read -r df; do
  case "$df" in
    docs/SCHEDULE.md|docs/DECISIONS.md|docs/RELEASE.md|docs/PRIVACY.md|docs/REVIEW.md|docs/UX-REVIEW.md) continue ;;
    docs/meetings/*|docs/_archive/*) continue ;;
  esac
  leak_exempt "$df" && continue
  n=$(grep -cE '(오픈|출시|런칭|개소식|정식 ?오픈|그랜드 ?오픈)[^|]{0,30}20[0-9]{2}[-.][0-9]{1,2}|20[0-9]{2}[-.][0-9]{1,2}[^|]{0,20}(오픈|출시|런칭|개소식)' "$df" 2>/dev/null || true)
  n=${n:-0}
  if [ "$n" -gt 0 ]; then
    LEAK_TOTAL=$((LEAK_TOTAL+n))
    LEAK_FILES="$LEAK_FILES $(basename "$df"):$n"
  fi
done <<< "$(find docs -name '*.md' -type f 2>/dev/null | sort)"

if [ "$LEAK_TOTAL" -eq 0 ]; then
  ok "설계 문서에 오픈 일자 사본 없음"
else
  warn "오픈 일자가 설계 문서 $LEAK_TOTAL 곳에 직접 적혀 있음 —$LEAK_FILES"
  warn "  → 날짜를 지우고 마일스톤 이름으로 바꾼다(진실 = docs/SCHEDULE.md). 일정이 바뀌면 한 곳만 고치게 된다."
fi
echo ""

# ============================================================
# FEAT(기능 목록) 참조 정합 — 파생물 가드
#    rules/methodology/templates.md ③⁺ 와 짝.
#    FEAT 는 파생물이다: 자체 정의를 갖지 않고 REQ·POL·SCR·DEC·TC 를 가리킨다.
#    → 참조가 끊기면(원본 ID 소멸·오타) FEAT 가 조용히 stale 해진다. 그것을 잡는다.
#    FEAT-## / FEAT-{DOMAIN}-## 는 문서 로컬 ID 이므로 검사 대상이 아니다(INDEX 비추적).
#    도메인 분할(docs/FEAT-{도메인}.md) 과 도메인별 원본(docs/domains/) 을 함께 훑는다.
#    기능 행에 근거 REQ 가 없으면 요건 누락 신호이므로 실패로 잡는다(③⁺-3).
#    FEAT 가 없으면 warn 으로 알리고 넘어간다(요건 분석 전 단계일 수 있음).
# ============================================================

# 참조 ID 가 원본 문서에 실재하는지 — 도메인 분할(docs/domains/) 포함
# 결정 로그 — 선언된 구조에서는 도메인 폴더의 DECISIONS.md 도 함께 본다
DEC_FILES=(docs/DECISIONS.md)
if [ "$DECL" = 1 ]; then
  DEC_FILES=(); [ -f docs/DECISIONS.md ] && DEC_FILES+=(docs/DECISIONS.md)
  for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do [ -f "$d/DECISIONS.md" ] && DEC_FILES+=("$d/DECISIONS.md"); done
  [ ${#DEC_FILES[@]} -eq 0 ] && DEC_FILES=(/dev/null)
fi
# 원본 ID 집합은 한 번만 뽑는다. 참조마다 다시 뽑으면 느리고, 무엇보다 `… | grep -q` 는
# 찾자마자 끝나면서 앞 명령을 끊어(SIGPIPE) pipefail 아래에서 "없음"으로 오판한다 —
# 결정 로그에 있는 DEC 가 끊긴 참조로 잡히던 원인이다. 여기서는 입력을 끝까지 읽는다.
FEAT_SRC_REQ=$(extract_ids REQ "${REQ_FILES[@]}" 2>/dev/null || true)
FEAT_SRC_POL=$(extract_ids POL "${POL_FILES[@]}" 2>/dev/null || true)
FEAT_SRC_TC=$(extract_ids TC "${TC_FILES[@]}" 2>/dev/null || true)
FEAT_SRC_DEC=$(strip_code_blocks "${DEC_FILES[@]}" || true)
feat_ref_exists() {
  local rid="$1" f d
  case "$(id_type "$rid")" in
    SCR)
      # 화면은 '파일 = ID' 규칙 — 언급이 아니라 파일 실재로 판정한다
      [ -f "docs/screens/$rid.md" ] && return 0
      if [ "$DECL" = 1 ]; then
        for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do
          [ -f "$d/$rid.md" ] && return 0
          [ -f "$d/screens/$rid.md" ] && return 0
        done
        return 1
      fi
      for f in docs/domains/*/"$rid".md docs/domains/*/screens/"$rid".md; do
        [ -f "$f" ] && return 0
      done
      return 1 ;;
    REQ) grep -xF -- "$rid" <<< "$FEAT_SRC_REQ" > /dev/null ;;
    POL) grep -xF -- "$rid" <<< "$FEAT_SRC_POL" > /dev/null ;;
    TC)  grep -xF -- "$rid" <<< "$FEAT_SRC_TC"  > /dev/null ;;
    DEC) grep -F -- "$rid" <<< "$FEAT_SRC_DEC" > /dev/null ;;
    *)   return 0 ;;
  esac
}
# 기능 목록의 참조·행 문법 — ID 순서를 따른다
if [ "$LAYOUT_ORDER" = domain-first ]; then
  FEAT_REF_RE='\b[A-Z][A-Z0-9]{0,7}-(REQ|POL|SCR|DEC|TC)-([A-Z][A-Z0-9]*-)?[0-9]+(-[0-9]+)?'
  FEAT_ROW_RE='^\|[[:space:]]*[A-Z][A-Z0-9]*-FEAT-[A-Za-z0-9-]+[[:space:]]*\|'
  FEAT_REQ_RE='[A-Z][A-Z0-9]*-REQ-([A-Z][A-Z0-9]*-)?[0-9#]+'
else
  FEAT_REF_RE='\b(REQ|POL|SCR|DEC|TC)-[A-Z]*-?[0-9]+'
  FEAT_ROW_RE='^\|[[:space:]]*FEAT-[A-Za-z0-9-]+[[:space:]]*\|'
  FEAT_REQ_RE='REQ-[A-Z]*-?[0-9#]+'
fi
echo "FEAT 참조 정합 (파생물 가드)"
shopt -s nullglob
FEAT_FILES=(docs/FEAT*.md)
FEAT_DOMAIN_N=0
if [ "$DECL" = 1 ]; then
  FEAT_ROOT_N=${#FEAT_FILES[@]}
  for d in ${DOMAIN_DIRS[@]+"${DOMAIN_DIRS[@]}"}; do FEAT_FILES+=("$d"/FEAT*.md); done
  FEAT_DOMAIN_N=$(( ${#FEAT_FILES[@]} - FEAT_ROOT_N ))
fi
shopt -u nullglob
if [ ${#FEAT_FILES[@]} -eq 0 ]; then
  warn "FEAT 문서 없음 — 개발 착수 전 기능 목록 미작성(작성 시 templates.md ③⁺ 규칙 준수)"
else
  for ff in "${FEAT_FILES[@]}"; do
    flabel="[$(basename "$ff" .md)]"
    # 도메인 폴더의 기능 목록은 어느 도메인 것인지 보이게 한다 — [STR/FEAT]
    [ "$(dirname "$ff")" != docs ] && flabel="[${ff#docs/}]" && flabel="${flabel%.md]}]"
    # 선언된 구조에서 루트 FEAT 는 도메인 문서로 보내는 이동 안내일 수 있다 —
    # 기능 행도 파생 선언도 없고 도메인 기능 목록이 따로 있으면 검사 대상이 아니다.
    if [ "$DECL" = 1 ] && [ "$(dirname "$ff")" = docs ] && [ "$FEAT_DOMAIN_N" -gt 0 ] \
       && ! grep -q '파생물이다' "$ff" && ! strip_code_blocks "$ff" | grep -E "$FEAT_ROW_RE" > /dev/null; then
      ok "$flabel 기능 행 없음 — 도메인 기능 목록으로 보내는 이동 안내로 본다"
      continue
    fi

    # 1) 파생 선언 헤더 — 이게 없으면 FEAT 가 '네 번째 진실'로 오독된다
    if grep -q '파생물이다' "$ff"; then
      ok "$flabel 파생 선언 헤더 존재"
    else
      miss "$flabel 파생 선언 헤더 없음 — '파생물이다 / 단일 진실은 REQ·POL·screens·DECISIONS' 명시 필요 (templates.md ③⁺-1)"
    fi

    # 2) 참조 ID 실재 검사 (양식의 플레이스홀더 ### 는 대상이 아니다 — 숫자만 매칭)
    BROKEN=0; CHECKED=0
    while IFS= read -r rid; do
      [ -z "$rid" ] && continue
      CHECKED=$((CHECKED+1))
      if ! feat_ref_exists "$rid"; then
        case "$(id_type "$rid")" in
          REQ) miss "$flabel 끊긴 참조 $rid — REQ.md·INDEX.md·domains/ 에 없음" ;;
          POL) miss "$flabel 끊긴 참조 $rid — POL.md·domains/ 에 없음" ;;
          SCR) miss "$flabel 끊긴 참조 $rid — docs/screens/$rid.md·domains/ 에 없음 (미정이면 (미정) 으로 적는다)" ;;
          DEC) miss "$flabel 끊긴 참조 $rid — DECISIONS.md 에 없음(의사결정 로그 팩 필요)" ;;
          TC)  miss "$flabel 끊긴 참조 $rid — TC.md·domains/ 에 없음" ;;
        esac
        BROKEN=$((BROKEN+1))
      fi
    done <<< "$(strip_code_blocks "$ff" | grep -oE "$FEAT_REF_RE" | drop_nonid | sort -u)"

    if [ "$CHECKED" -eq 0 ]; then
      warn "$flabel 참조 ID 0개 — 아직 양식 상태이거나, 파생물이 원본을 가리키지 않는다(근거 ID 표기 필요·templates.md ③⁺-3)"
    elif [ "$BROKEN" -eq 0 ]; then
      ok "$flabel 참조 ID $CHECKED 종 전부 실재 (REQ·POL·SCR·DEC·TC)"
    fi

    # 3) 근거 없는 기능 행 — 요건 누락 신호 (templates.md ③⁺-3)
    #    기능 행 = '| FEAT-…' 로 시작하는 표 행. 근거 칸에 REQ 가 없으면 지어낸 기능이거나 REQ 미작성.
    FEAT_ROWS=$(strip_code_blocks "$ff" | grep -E "$FEAT_ROW_RE" || true)
    NOREQ=$(printf '%s\n' "$FEAT_ROWS" | grep -c . || true)
    WITHREQ=$(printf '%s\n' "$FEAT_ROWS" | grep -cE "$FEAT_REQ_RE" || true)
    ROWS=${NOREQ:-0}; HAVE=${WITHREQ:-0}
    if [ "$ROWS" -eq 0 ]; then
      warn "$flabel 기능 행 0개 — 아직 기능 목록 미작성(요건 분석 후 templates.md ③⁺ 절차로 파생)"
    elif [ "$HAVE" -lt "$ROWS" ]; then
      miss "$flabel 근거 REQ 없는 기능 행 $((ROWS-HAVE))/$ROWS 개 — 지어낸 기능이거나 요건 누락 (③⁺-3: 근거를 못 달면 REQ 를 먼저 만든다)"
    else
      ok "$flabel 기능 행 $ROWS 개 전부 근거 REQ 보유"
    fi
  done
fi
echo ""

# ---- 프로젝트 고유 검사 ----
# 킷은 이 파일을 만들기만 하고 이후로 건드리지 않는다. 프로젝트가 자기 검사를 여기에 적으면
# 업그레이드가 지우지 않는다. (종전에는 이 파일 안에 직접 적었고, 그래서 업그레이드가 통째로 덮었다.)
if [ -f scripts/check-project.sh ]; then
  # shellcheck disable=SC1091
  . scripts/check-project.sh
  echo ""
fi

echo ""
if [ "$FAIL" -eq 0 ]; then
  printf '\033[32mALL GREEN\033[0m  (warning 은 Phase 0/1 진행 신호일 수 있음)\n'
  exit 0
else
  printf '\033[31mFAILED — %d 항목 실패\033[0m\n' "$FAIL"
  exit 1
fi
