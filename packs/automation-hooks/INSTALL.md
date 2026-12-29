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
- `bash scripts/build-owner.sh status` → `빌드 담당: 없음` 이 나오면 빌드 가드 준비 완료

### 2. 여러 세션을 돌린다면 — 막을 빌드 명령 적기

`.claude/build-guard.json` 의 `block` 에 프로젝트의 프로토타입 빌드·화면 검사 명령을 정규식으로 추가한다(기본값은 킷의 화면설계서 빌드뿐). `.gitignore` 에 `.claude/build-owner` 와 빌드 대기열(`prototype/BUILD-QUEUE.md`)을 넣는다. 혼자 작업하면 이 단계는 건너뛴다.

### 3. 1.0.0 에서 올리는 경우

팩을 다시 설치하면 새 파일은 들어오지만, 이미 설치된 팩의 `.claude/settings.json` 병합분과 `CLAUDE.md` 안내 줄은 보존되어 **빌드 가드가 훅으로 등록되지 않는다.** 둘 중 하나를 한다.

- `kit-install uninstall automation-hooks <project-dir>` 뒤 다시 `kit-install pack automation-hooks <project-dir>`
- 또는 `.claude/settings.json` 의 `hooks.PreToolUse` 에 팩의 `.claude/settings.snippet.json` 에 있는 `build-guard.py` 항목을 손으로 추가

## 주의

- **Python 3 필요** — `python3` 명령 접근 가능해야 함
- 훅이 오작동해 흐름을 막으면 `.claude/settings.json`에서 해당 훅 항목만 지우고 재시작

## 제거

```bash
python3 /path/to/planning-kit/kit/tools/kit-install uninstall automation-hooks <project-dir>
```

파일 삭제 · 슬롯 블록 제거 · 설정 병합분 되돌리기를 수행한다. `docs/` 아래 기록물은 남긴다 — 함께 지우려면 `--purge`(되돌릴 수 없다).
