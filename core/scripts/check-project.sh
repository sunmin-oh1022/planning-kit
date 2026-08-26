#!/usr/bin/env bash
# check-project.sh — **이 프로젝트만의 검사**를 적는 곳. 킷은 이 파일을 만들기만 하고, 이후로는 건드리지 않는다.
#
# 왜 나뉘어 있나:
#   `check-docs.sh` 는 킷이 소유한다 — 킷을 올리면 갱신된다. 그런데 프로젝트마다 자기 검사가
#   생긴다(회귀 스위트 단정 개수, 산출물 스냅샷 일치, 도메인 고유 규칙 …). 그걸 `check-docs.sh` 안에
#   적어 두면 **다음 업그레이드가 통째로 지운다.** 그래서 프로젝트 몫을 이 파일로 뺐다.
#   여기 적은 것은 업그레이드가 절대 덮지 않는다.
#
# 어떻게 동작하나:
#   `check-docs.sh` 가 마지막에 이 파일을 **source** 한다. 그러니 아래를 그대로 쓸 수 있다.
#     ok "…"    통과 한 줄
#     warn "…"  경고 (종료 코드에 영향 없음 — 진행 신호)
#     miss "…"  실패 (FAIL 증가 → check-docs.sh 가 FAILED 로 끝난다)
#     section "…"  구획 제목
#   실행 위치는 **프로젝트 루트**다(check-docs.sh 가 이미 cd 해 둔다).
#
# 규칙 두 가지:
#   1. **`exit` 을 쓰지 않는다.** source 되므로 `exit` 은 check-docs.sh 를 통째로 끝내 버려,
#      뒤에 올 판정과 요약이 사라진다. 실패는 `miss` 로 알린다.
#   2. **판단을 넣지 않는다.** 여기 들어갈 것은 참/거짓이 기계적으로 갈리는 사실뿐이다.
#      "이 문구가 적절한가" 같은 건 검사가 아니라 검토(spec-self-review)의 몫이다.
#
# 지우고 싶으면 지워도 된다 — 없으면 check-docs.sh 는 이 단계를 건너뛴다.

section "P. 프로젝트 고유 검사"

# 예시 — 실제 검사로 바꿔 쓴다. (예시를 지우고 시작해도 된다)
#
# # 회귀 스위트의 단정 개수가 줄지 않았나 (줄었다면 누가 검증을 지운 것)
# MIN_ASSERTS=100
# N=$(grep -c "^\s*t(" scripts/tests/*.js 2>/dev/null || echo 0)
# if [ "$N" -lt "$MIN_ASSERTS" ]; then
#   miss "회귀 단정 $N 개 — 기준 $MIN_ASSERTS 미만. 검증이 사라졌는지 확인한다"
# else
#   ok "회귀 단정 $N 개 (기준 $MIN_ASSERTS 이상)"
# fi
#
# # 배포 스냅샷이 소스와 같은가
# if [ -f dist/index.html ] && ! cmp -s src/index.html dist/index.html; then
#   miss "dist/index.html 이 소스와 다르다 — 재빌드 필요"
# fi

ok "프로젝트 고유 검사 없음 (scripts/check-project.sh 에 추가한다)"
