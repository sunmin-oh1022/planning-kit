# INSTALL — decision-log 팩 설치

> 전제: planning-kit **core**가 이미 설치된 프로젝트. 소요: 3분.

## 설치

```bash
python3 /path/to/planning-kit/kit/tools/kit-install pack decision-log <project-dir>
```

파일 복사 · `CLAUDE.md` 슬롯 주입 · 설정 병합까지 이 한 줄이 전부 처리한다. 다시 실행해도 안전하다(같은 팩의 이전 주입 블록을 지우고 다시 넣는다).

확인: `python3 /path/to/planning-kit/kit/tools/kit-install doctor <project-dir>`

## 설치 후 — 사람이 해야 하는 것

### 1. 기존 프로젝트에 도입하는 경우 (마이그레이션)

이미 미결 항목이 흩어져 있다면 첫 실행에서 일괄 이관한다:
```
"POL/REQ의 (협의 필요), ROADMAP §6, REVIEW의 🔴 미결, 회의록 추적표를 훑어서
DECISIONS.md로 이관해줘. 결정권자·기한 빈 건 물어봐."
```
기존 회의록·일정 문서는 `docs/meetings/`로 모으고(파일명 `YYYY-MM-DD_제목.md`), 이후 원본 수정 금지.

### 2. 확인

- 새 세션에서 "결정 반영" · "요즘 뭐가 미결이지?" 트리거 → `decision-sync` 자동 제안
- `docs/meetings/README.md` 존재 확인 (`docs/DECISIONS.md` 는 core 가 깐다)

## 제거

```bash
python3 /path/to/planning-kit/kit/tools/kit-install uninstall decision-log <project-dir>
```

파일 삭제 · 슬롯 블록 제거 · 설정 병합분 되돌리기를 수행한다. `docs/` 아래 기록물은 남긴다 — 함께 지우려면 `--purge`(되돌릴 수 없다).
