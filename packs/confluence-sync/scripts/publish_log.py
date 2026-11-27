"""게시 기록(docs/PUBLISH-LOG.md)에 한 줄을 더한다.

게시처(Confluence·Notion·공유 문서·PDF 전달 …)와 무관한 공통 형식이다. 형식의 단일 진실은
core `rules/behavior.md` §3.8. 파일이 없으면 머리말과 함께 만든다 — 게시하지 않는 프로젝트에는
이 파일이 생기지 않는다.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

LOG = Path("docs/PUBLISH-LOG.md")
HEADER = """# 게시 기록

> 기획 문서를 프로젝트 밖(위키·공유 문서·PDF 전달 등)으로 내보낼 때마다 한 줄씩 적는다. 행은 지우지 않는다.
> 문서 칸에는 파일 경로를 적고, 폴더째 게시했으면 `docs/screens/` 처럼 `/` 로 끝낸다. 형식: `rules/behavior.md` §3.8

| 게시 일시 | 문서 | 게시처 | 링크 | 메모 |
| --- | --- | --- | --- | --- |
"""


def _cell(value: str) -> str:
    return (value or "").replace("|", "\\|").replace("\n", " ").strip()


def append(root: Path, doc: str, place: str, link: str = "", memo: str = "", when: datetime | None = None) -> Path:
    """root 기준 docs/PUBLISH-LOG.md 에 한 줄을 더하고 그 경로를 돌려준다."""
    log = root / LOG
    if not log.exists():
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(HEADER, encoding="utf-8")
    text = log.read_text(encoding="utf-8")
    stamp = (when or datetime.now()).strftime("%Y-%m-%d %H:%M")
    row = f"| {stamp} | `{_cell(doc)}` | {_cell(place)} | {_cell(link)} | {_cell(memo)} |\n"
    log.write_text(text + ("" if text.endswith("\n") else "\n") + row, encoding="utf-8")
    return log
