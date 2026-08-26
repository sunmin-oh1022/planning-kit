# INSTALL — ux-review 팩 설치

> 전제: planning-kit **core**가 이미 설치된 프로젝트. 소요: 3분.

## 설치

```bash
python3 /path/to/planning-kit/kit/tools/kit-install pack ux-review <project-dir>
```

파일 복사 · `CLAUDE.md` 슬롯 주입 · 설정 병합까지 이 한 줄이 전부 처리한다. 다시 실행해도 안전하다(같은 팩의 이전 주입 블록을 지우고 다시 넣는다).

확인: `python3 /path/to/planning-kit/kit/tools/kit-install doctor <project-dir>`

## 설치 후 — 사람이 해야 하는 것

### 1. core rules/ux.md 슬롯 (선택)

core `rules/ux.md`는 이미 ux-review 스킬을 참조하는 문구가 있다. 팩 설치 후 자동 활성. 추가 편집 불필요.

### 2. 확인

- 새 세션에서 "UX 리뷰해줘" · "이 화면 사용성 점검" 트리거 → 스킬 자동 제안
- SCR/FLOW 문서에 `flow: <라벨>` 남기면 해당 플로우 규칙 자동 물음

## 제거

```bash
python3 /path/to/planning-kit/kit/tools/kit-install uninstall ux-review <project-dir>
```

파일 삭제 · 슬롯 블록 제거 · 설정 병합분 되돌리기를 수행한다. `docs/` 아래 기록물은 남긴다 — 함께 지우려면 `--purge`(되돌릴 수 없다).
