# INSTALL — confluence-sync 팩 설치

> 전제: planning-kit **core** 설치된 프로젝트. Python 3 사용 가능. Confluence Cloud API 토큰 발급 완료.

## 설치

```bash
python3 /path/to/planning-kit/kit/tools/kit-install pack confluence-sync <project-dir>
```

파일 복사 · `CLAUDE.md` 슬롯 주입 · 설정 병합까지 이 한 줄이 전부 처리한다. 다시 실행해도 안전하다(같은 팩의 이전 주입 블록을 지우고 다시 넣는다).

확인: `python3 /path/to/planning-kit/kit/tools/kit-install doctor <project-dir>`

## 설치 후 — 사람이 해야 하는 것

### 1. Python 의존성 설치

```bash
pip install -r scripts/requirements.txt
```

### 2. 로컬 시크릿 설정

```bash
cp .env.confluence.example .env.confluence.local
# 편집기로 .env.confluence.local 열어서 아래 4개 값 입력:
#   CONFLUENCE_URL=https://your-org.atlassian.net/wiki
#   CONFLUENCE_USER=you@example.com
#   CONFLUENCE_API_TOKEN=<Atlassian API token>
#   CONFLUENCE_SPACE_KEY=<space key>
```

### 3. .gitignore 확인

`.env.confluence.local`이 반드시 `.gitignore`에 있어야 함 (API 토큰 유출 방지).

### 4. 첫 동기화

```bash
bash scripts/sync.sh
```

## 제거

```bash
python3 /path/to/planning-kit/kit/tools/kit-install uninstall confluence-sync <project-dir>
```

파일 삭제 · 슬롯 블록 제거 · 설정 병합분 되돌리기를 수행한다. `docs/` 아래 기록물은 남긴다 — 함께 지우려면 `--purge`(되돌릴 수 없다).
