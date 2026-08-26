# INSTALL — automation-hooks 팩 설치

> 전제: planning-kit **core**가 이미 설치된 프로젝트. 소요: 5분.

## 설치

```bash
python3 /path/to/planning-kit/kit/tools/kit-install pack automation-hooks <project-dir>
```

파일 복사 · `CLAUDE.md` 슬롯 주입 · 설정 병합까지 이 한 줄이 전부 처리한다. 다시 실행해도 안전하다(같은 팩의 이전 주입 블록을 지우고 다시 넣는다).

확인: `python3 /path/to/planning-kit/kit/tools/kit-install doctor <project-dir>`

## 설치 후 — 사람이 해야 하는 것

### 1. 확인

- 새 Claude Code 세션 시작 → 훅 로드 (오류 없이 시작되면 OK)
- `sed 's/v0.1/v0.2/g'` 같은 위험 명령 시도 → `pre-danger-guard`가 차단
- `docs/PRD.md` 편집 후 저장 → `post-edit-check`가 자동으로 `check-docs.sh` 실행

## 주의

- **Python 3 필요** — `python3` 명령 접근 가능해야 함
- 훅이 오작동해 흐름을 막으면 `.claude/settings.json`에서 해당 훅 항목만 지우고 재시작

## 제거

```bash
python3 /path/to/planning-kit/kit/tools/kit-install uninstall automation-hooks <project-dir>
```

파일 삭제 · 슬롯 블록 제거 · 설정 병합분 되돌리기를 수행한다. `docs/` 아래 기록물은 남긴다 — 함께 지우려면 `--purge`(되돌릴 수 없다).
