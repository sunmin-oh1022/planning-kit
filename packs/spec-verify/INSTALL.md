# INSTALL — spec-verify 팩 설치

> 전제: planning-kit **core**가 이미 설치된 프로젝트. 소요: 5분.

## 설치

```bash
python3 /path/to/planning-kit/kit/tools/kit-install pack spec-verify <project-dir>
```

파일 복사 · `CLAUDE.md` 슬롯 주입 · 설정 병합까지 이 한 줄이 전부 처리한다. 다시 실행해도 안전하다(같은 팩의 이전 주입 블록을 지우고 다시 넣는다).

확인: `python3 /path/to/planning-kit/kit/tools/kit-install doctor <project-dir>`

## 설치 후 — 사람이 해야 하는 것

### 1. 확인

- 새 Claude Code 세션에서 "검증 루프 돌려줘" · "이 기능 구체화해줘" · "셀프 검토" 트리거 → 스킬 자동 제안
- `docs/REVIEW.md` 존재 확인

## 제거

```bash
python3 /path/to/planning-kit/kit/tools/kit-install uninstall spec-verify <project-dir>
```

파일 삭제 · 슬롯 블록 제거 · 설정 병합분 되돌리기를 수행한다. `docs/` 아래 기록물은 남긴다 — 함께 지우려면 `--purge`(되돌릴 수 없다).
