#!/usr/bin/env python3
"""Build and verify a versioned, single-file planning baseline document."""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import mimetypes
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_layout  # noqa: E402 — 프로젝트 구조 선언(.planning/kit.json 의 layout) 판독, 킷과 같은 계약


DEFAULT_GROUPS = [
    {
        "label": "현재 상태·기본 정의",
        "description": "프로젝트 상태와 범위·용어·일정",
        "files": [
            "docs/CURRENT-STATE.md",
            "docs/PRD.md",
            "docs/glossary.md",
            "docs/SCHEDULE.md",
        ],
    },
    {
        "label": "구조·정책",
        "description": "정보구조와 공통 정책·표현 기준",
        "files": ["docs/IA.md", "docs/POL.md", "docs/UI.md"],
    },
    {
        "label": "요건·기능",
        "description": "요구사항과 기능 범위",
        "files": ["docs/REQ.md", "docs/INDEX.md", "docs/FEAT.md"],
        "globs": ["docs/FEAT-*.md"],
    },
    {
        "label": "화면·흐름",
        "description": "화면 정의와 사용자 흐름",
        "globs": ["docs/screens/*.md", "docs/flows/*.md"],
    },
    {
        "label": "검증·결정",
        "description": "완료 기준과 결정·확인·검토 항목",
        "files": [
            "docs/TC.md",
            "docs/DECISIONS.md",
            "docs/QUESTIONS.md",
            "docs/BACKLOG.md",
            "docs/REVIEW.md",
        ],
    },
]

VERSION_RE = re.compile(r"^v(\d+)\.(\d+)(?:\.(\d+))?$")
CHANGELOG_NAME = "BASELINE-CHANGELOG.md"


def digest(value: bytes | str) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def version_key(value: str) -> tuple[int, int, int]:
    match = VERSION_RE.fullmatch(value)
    if not match:
        raise ValueError("버전은 v0.1 또는 v0.1.1 형식이어야 합니다.")
    return tuple(int(part or 0) for part in match.groups())


def safe_project_path(root: Path, value: str) -> Path:
    target = (root / value).resolve()
    try:
        target.relative_to(root)
    except ValueError as error:
        raise ValueError(f"프로젝트 밖 경로는 사용할 수 없습니다: {value}") from error
    return target


def load_config(root: Path) -> dict:
    path = root / ".planning" / "baseline.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(".planning/baseline.json은 JSON 객체여야 합니다.")
    return data


def domain_groups(root: Path, layout: dict) -> list[dict]:
    """구조가 선언된 프로젝트의 기본 묶음 — 루트 docs/ 문서마다 도메인 폴더의 같은 문서를 잇는다.
    (도메인 우선 프로젝트는 루트 docs/REQ.md 가 이동 안내이고 본문은 docs/STR/REQ.md 에 있다)"""
    dirs = [d for _, d in kit_layout.domain_dirs(root, layout)]
    groups = []
    for group in DEFAULT_GROUPS:
        files = list(group.get("files", []))
        globs = list(group.get("globs", []))
        for d in dirs:
            files += [d + value[len("docs"):] for value in group.get("files", []) if value.startswith("docs/")]
            globs += [d + value[len("docs"):] for value in group.get("globs", []) if value.startswith("docs/")]
        groups.append({**group, "files": files, "globs": globs})
    return groups


def discover(root: Path, config: dict, layout: dict | None = None) -> tuple[list[dict], list[Path], list[str]]:
    groups = config.get("groups")
    if not groups:
        groups = domain_groups(root, layout) if layout else DEFAULT_GROUPS
    if not isinstance(groups, list):
        raise ValueError("baseline.json의 groups는 배열이어야 합니다.")
    seen: set[Path] = set()
    selected: list[Path] = []
    omitted: list[str] = []
    normalized_groups: list[dict] = []
    for raw_group in groups:
        label = str(raw_group.get("label") or "기타")
        description = str(raw_group.get("description") or "")
        group_files: list[Path] = []
        for value in raw_group.get("files", []):
            candidate = safe_project_path(root, str(value))
            if candidate.is_file() and candidate.suffix.lower() == ".md":
                group_files.append(candidate)
            elif not (layout and value not in [f for g in DEFAULT_GROUPS for f in g.get("files", [])]):
                omitted.append(str(value))  # 도메인 폴더에 없는 문서는 '빠진 문서'로 세지 않는다
        for pattern in raw_group.get("globs", []):
            if ".." in Path(str(pattern)).parts:
                raise ValueError(f"프로젝트 밖 glob은 사용할 수 없습니다: {pattern}")
            for candidate in sorted(root.glob(str(pattern))):
                resolved = candidate.resolve()
                safe_project_path(root, str(resolved.relative_to(root)))
                if resolved.is_file() and resolved.suffix.lower() == ".md":
                    group_files.append(resolved)
        unique = []
        for candidate in group_files:
            if candidate in seen:
                continue
            seen.add(candidate)
            selected.append(candidate)
            unique.append(candidate)
        if unique:
            normalized_groups.append(
                {"label": label, "description": description, "files": unique}
            )
    if not selected:
        raise ValueError("통합할 기획 Markdown 문서를 찾지 못했습니다.")
    return normalized_groups, selected, omitted


def strip_frontmatter(text: str) -> tuple[str, dict[str, str]]:
    match = re.match(r"^---\n([\s\S]*?)\n---\n?", text)
    if not match:
        return text, {}
    metadata = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip().strip('"')
    return text[match.end() :], metadata


def first_heading(text: str, fallback: str) -> str:
    body, _ = strip_frontmatter(text)
    match = re.search(r"^#\s+(.+)$", body, flags=re.MULTILINE)
    return match.group(1).strip() if match else fallback


def doc_id(relative: str) -> str:
    return "doc-" + hashlib.sha1(relative.encode("utf-8")).hexdigest()[:12]


def split_table_row(line: str) -> list[str]:
    value = line.strip()
    if value.startswith("|"):
        value = value[1:]
    if value.endswith("|"):
        value = value[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", value)]


def is_table_separator(line: str) -> bool:
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def heading_slug(text: str) -> str:
    """GitHub 자동 앵커와 같은 규칙 — 원문의 `[…](#앵커)` 가 가리키는 이름."""
    raw = unquote(text).lower()
    raw = re.sub(r"[^\w\s-]", "", raw, flags=re.UNICODE)
    return "".join("-" if ch.isspace() else ch for ch in raw).strip("-")


class MarkdownRenderer:
    def __init__(self, root: Path, aliases: dict[str, str]):
        self.root = root
        self.aliases = aliases
        self.assets: dict[str, dict] = {}
        self.current: str | None = None  # 지금 그리는 문서의 id — 문서 안 앵커의 범위

    def inline(self, value: str, source: Path) -> str:
        tokens: list[str] = []

        def token(markup: str) -> str:
            tokens.append(markup)
            return f"\x00{len(tokens)-1}\x00"

        value = re.sub(
            r"`([^`]+)`",
            lambda match: token(f"<code>{html.escape(match.group(1))}</code>"),
            value,
        )

        def image(match: re.Match) -> str:
            alt, raw_url = match.group(1), match.group(2).strip()
            if re.match(r"https?://", raw_url):
                return token(
                    f'<img src="{html.escape(raw_url, quote=True)}" alt="{html.escape(alt, quote=True)}">'
                )
            target = (source.parent / unquote(raw_url)).resolve()
            try:
                target.relative_to(self.root)
            except ValueError:
                return token(f"<span>[이미지 경로 차단: {html.escape(raw_url)}]</span>")
            if not target.is_file() or target.stat().st_size > 10 * 1024 * 1024:
                return token(f"<span>[이미지 확인 필요: {html.escape(raw_url)}]</span>")
            media_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            data = target.read_bytes()
            relative = target.relative_to(self.root).as_posix()
            self.assets[relative] = {"path": relative, "sha256": digest(data)}
            encoded = base64.b64encode(data).decode("ascii")
            return token(
                f'<img src="data:{media_type};base64,{encoded}" alt="{html.escape(alt, quote=True)}">'
            )

        value = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", image, value)

        def wiki(match: re.Match) -> str:
            target = match.group(1).strip()
            label = (match.group(2) or target).strip()
            resolved = self.aliases.get(target.lower())
            if not resolved:
                return token(f"<code>{html.escape(label)}</code>")
            return token(f'<a href="#{resolved}">{html.escape(label)}</a>')

        value = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", wiki, value)

        def link(match: re.Match) -> str:
            label, raw_url = match.group(1), match.group(2).strip()
            if raw_url.startswith("#") and len(raw_url) > 1 and self.current:
                # 문서 안 앵커 — 여러 문서를 한 파일에 합치므로 문서 id 로 범위를 둔다
                href = f"#{self.current}--{heading_slug(raw_url[1:])}"
            elif raw_url.startswith(("http://", "https://", "mailto:", "#")):
                href = raw_url
            else:
                target = (source.parent / unquote(raw_url)).resolve()
                try:
                    relative = target.relative_to(self.root).as_posix()
                    resolved = self.aliases.get(Path(relative).stem.lower())
                    href = f"#{resolved}" if resolved else quote(__import__("os").path.relpath(target, self.root / "docs"))
                except ValueError:
                    return token(f'<span title="원문 참조 경로: {html.escape(raw_url, quote=True)}">{html.escape(label)}</span>')
            if href == "#":
                return token(f'<span title="원문에 목적지가 지정되지 않은 참조">{html.escape(label)}</span>')
            return token(
                f'<a href="{html.escape(href, quote=True)}">{html.escape(label)}</a>'
            )

        value = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, value)
        escaped = html.escape(value)
        escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
        escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
        escaped = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", escaped)
        for index, markup in enumerate(tokens):
            escaped = escaped.replace(f"\x00{index}\x00", markup)
        return escaped

    def render(self, text: str, source: Path) -> str:
        try:
            self.current = self.aliases.get(source.relative_to(self.root).as_posix().lower())
        except ValueError:
            self.current = None
        text, _ = strip_frontmatter(text)
        lines = text.splitlines()
        output: list[str] = []
        index = 0
        while index < len(lines):
            line = lines[index]
            if not line.strip():
                index += 1
                continue
            if line.startswith("```"):
                language = line[3:].strip()
                block = []
                index += 1
                while index < len(lines) and not lines[index].startswith("```"):
                    block.append(lines[index])
                    index += 1
                index += 1
                output.append(
                    f'<pre><code class="language-{html.escape(language, quote=True)}">'
                    + html.escape("\n".join(block))
                    + "</code></pre>"
                )
                continue
            heading = re.match(r"^(#{1,6})\s+(.+)$", line)
            if heading:
                level = len(heading.group(1))
                anchor = f' id="{html.escape(self.current)}--{html.escape(heading_slug(heading.group(2)), quote=True)}"' if self.current else ""
                output.append(f"<h{level}{anchor}>{self.inline(heading.group(2), source)}</h{level}>")
                index += 1
                continue
            if index + 1 < len(lines) and "|" in line and is_table_separator(lines[index + 1]):
                headers = split_table_row(line)
                index += 2
                rows = []
                while index < len(lines) and "|" in lines[index] and lines[index].strip():
                    rows.append(split_table_row(lines[index]))
                    index += 1
                output.append(
                    "<table><thead><tr>"
                    + "".join(f"<th>{self.inline(cell, source)}</th>" for cell in headers)
                    + "</tr></thead><tbody>"
                    + "".join(
                        "<tr>"
                        + "".join(
                            f"<td>{self.inline(row[column] if column < len(row) else '', source)}</td>"
                            for column in range(len(headers))
                        )
                        + "</tr>"
                        for row in rows
                    )
                    + "</tbody></table>"
                )
                continue
            if re.match(r"^\s*[-*+]\s+", line):
                items = []
                while index < len(lines) and re.match(r"^\s*[-*+]\s+", lines[index]):
                    items.append(re.sub(r"^\s*[-*+]\s+", "", lines[index]))
                    index += 1
                output.append("<ul>" + "".join(f"<li>{self.inline(item, source)}</li>" for item in items) + "</ul>")
                continue
            if re.match(r"^\s*\d+[.)]\s+", line):
                items = []
                while index < len(lines) and re.match(r"^\s*\d+[.)]\s+", lines[index]):
                    items.append(re.sub(r"^\s*\d+[.)]\s+", "", lines[index]))
                    index += 1
                output.append("<ol>" + "".join(f"<li>{self.inline(item, source)}</li>" for item in items) + "</ol>")
                continue
            if line.startswith(">"):
                quoted = []
                while index < len(lines) and lines[index].startswith(">"):
                    quoted.append(re.sub(r"^>\s?", "", lines[index]))
                    index += 1
                output.append(f"<blockquote>{self.render(chr(10).join(quoted), source)}</blockquote>")
                continue
            if re.fullmatch(r"\s*([-*_])\1{2,}\s*", line):
                output.append("<hr>")
                index += 1
                continue
            paragraph = [line.strip()]
            index += 1
            while index < len(lines):
                candidate = lines[index]
                if not candidate.strip() or candidate.startswith(("#", "```", ">")):
                    break
                if re.match(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)", candidate):
                    break
                if index + 1 < len(lines) and "|" in candidate and is_table_separator(lines[index + 1]):
                    break
                paragraph.append(candidate.strip())
                index += 1
            output.append(f"<p>{self.inline(' '.join(paragraph), source)}</p>")
        return "\n".join(output)


def without_fenced_examples(text: str) -> str:
    lines = []
    fence = None
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        else:
            lines.append(line)
    return "\n".join(lines)


def counts(documents: list[dict], layout: dict | None = None) -> dict[str, int]:
    """기준서 표지의 수치. 구조 선언이 있으면 그 ID 순서로 센다 —
    도메인 우선 프로젝트에서 종류 먼저 패턴으로 세면 STR-REQ-001·KYC-REQ-001 이 REQ-001 하나로 합쳐진다."""
    if layout and layout["id"]["order"] == "domain-first":
        req_re = re.compile(kit_layout.id_pattern("REQ", layout))
        dec_re = re.compile(r"(?<![A-Za-z0-9-])[A-Z][A-Z0-9]{0,7}-DEC-\d+(?![A-Za-z0-9]|-\d)")
        feat_row = re.compile(r"^\|\s*(?:[A-Z][A-Z0-9]*-FEAT-[A-Za-z0-9-]+|\d+)\s*\|")
    else:
        req_re = re.compile(r"\bREQ-(?:[A-Z][A-Z0-9]{0,7}-)*\d{3,4}\b")
        dec_re = re.compile(r"\b(?:DEC-[A-Z0-9-]+|D\d+)\b")
        feat_row = re.compile(r"^\|\s*(?:FEAT-[A-Za-z0-9-]+|\d+)\s*\|")
    requirements: set[str] = set()
    decisions: set[str] = set()
    questions: set[str] = set()
    feature_rows = 0
    for document in documents:
        name = Path(document["relative"]).name
        if layout and kit_layout.is_reference_only(document["relative"], layout):
            continue
        text = without_fenced_examples(document["text"])
        if name == "REQ.md":
            requirements.update(req_re.findall(text))
        elif name == "DECISIONS.md":
            decisions.update(dec_re.findall(text))
        elif name == "QUESTIONS.md":
            questions.update(re.findall(r"\bQ\d+\b", text))
        if name.startswith("FEAT"):
            feature_rows += sum(
                1
                for line in text.splitlines()
                if feat_row.match(line)
            )
    if layout and layout["id"]["order"] == "domain-first":
        # 파일 = ID 규칙. 루트에 남은 옛 `SCR-001.md`(도메인 문서로 보내는 이동 안내)는 세지 않는다.
        scr_re = re.compile(kit_layout.id_pattern("SCR", layout))
        flow_re = re.compile(kit_layout.id_pattern("FLOW", layout))
        live = [d for d in documents if not kit_layout.is_reference_only(d["relative"], layout)]
        screens = sum(1 for d in live if scr_re.fullmatch(Path(d["relative"]).stem))
        flows = sum(1 for d in live if flow_re.fullmatch(Path(d["relative"]).stem))
    else:
        screens = sum(1 for document in documents if "/screens/" in f"/{document['relative']}")
        flows = sum(1 for document in documents if "/flows/" in f"/{document['relative']}")
    return {
        "documents": len(documents),
        "requirements": len(requirements),
        "features": feature_rows,
        "decisions": len(decisions),
        "questions": len(questions),
        "screens": screens,
        "flows": flows,
    }


def infer_title(root: Path, documents: list[dict]) -> str:
    prd = next(
        (document for document in documents if Path(document["relative"]).name == "PRD.md"),
        None,
    )
    if not prd:
        return f"{root.name} 통합 기획 기준서"
    project_name = re.split(r"\s+[—–-]\s+", prd["title"], maxsplit=1)[0].strip()
    if "통합 기획 기준서" in project_name:
        return project_name
    return f"{project_name} 통합 기획 기준서"


def ensure_changelog(path: Path, version: str, date: str, summary: str, author: str) -> str:
    row = f"| {version} | {date} | 초안 | {summary} | {author or '—'} |"
    if not path.exists():
        text = f"""# 통합 기획 기준서 — 개정 이력

> 원본 기획 문서를 기준으로 생성한 통합 열람본의 버전별 변경 내용을 관리한다.

| 버전 | 기준일 | 상태 | 주요 변경 내용 | 작성·확인 |
| --- | --- | --- | --- | --- |
{row}

## 형상관리 원칙

1. 원본 Markdown이 단일 기준이며 HTML은 읽기용 파생 산출물이다.
2. 현재 버전 HTML 하나를 갱신한다. 사용자 요청 시에만 버전 변경·동결하며 동결본은 덮어쓰지 않는다.
3. 원문의 승인 상태와 기준서 버전은 별도로 관리한다.
4. 각 버전의 manifest로 원문 경로와 SHA-256을 추적한다.
"""
        return text
    text = path.read_text(encoding="utf-8")
    if re.search(rf"^\|\s*{re.escape(version)}\s*\|", text, flags=re.MULTILINE):
        return text
    separator = re.search(r"^\|\s*-{3,}.*$", text, flags=re.MULTILINE)
    if not separator:
        raise ValueError(f"개정 이력 표를 찾지 못했습니다: {path}")
    insert_at = separator.end()
    text = text[:insert_at] + "\n" + row + text[insert_at:]
    return text


def previous_manifest(docs: Path, stem: str, current_version: str) -> dict | None:
    candidates = []
    pattern = re.compile(rf"^{re.escape(stem)}_(v\d+\.\d+(?:\.\d+)?)\.manifest\.json$")
    for path in docs.glob(f"{stem}_v*.manifest.json"):
        match = pattern.match(path.name)
        if not match or match.group(1) == current_version:
            continue
        try:
            candidates.append((version_key(match.group(1)), path))
        except ValueError:
            continue
    if not candidates:
        return None
    _, path = max(candidates)
    return json.loads(path.read_text(encoding="utf-8"))


def changes(previous: dict | None, documents: list[dict]) -> dict[str, list[str]]:
    before = {item["path"]: item["sha256"] for item in (previous or {}).get("source_documents", [])}
    after = {item["relative"]: item["sha256"] for item in documents}
    return {
        "added": sorted(after.keys() - before.keys()),
        "modified": sorted(path for path in after.keys() & before.keys() if after[path] != before[path]),
        "removed": sorted(before.keys() - after.keys()),
    }


def build_css() -> str:
    return """
:root{--shell-max:calc(297mm + 288px);--shell-padding:24px;--menu-inset:10px;--ink:#20242b;--muted:#647080;--line:#dbe1e9;--accent:#006bdf;--soft:#f4f7fb;--nav:#202c3d}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#e9edf2;color:var(--ink);font:12px/1.65 -apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Noto Sans KR','Malgun Gothic',sans-serif}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}h1,h2,h3,h4,p{margin-top:0}h1{font-size:28px;line-height:1.35;letter-spacing:-.035em}h2{font-size:17px;margin:24px 0 10px;padding-bottom:8px;border-bottom:1px solid var(--line)}h3{font-size:13px;margin:17px 0 7px}p{margin-bottom:9px}ul,ol{padding-left:20px}table{width:100%;border-collapse:collapse;margin:10px 0 18px;font-size:11px}th,td{border:1px solid var(--line);padding:8px 9px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:var(--soft)}code{font:10px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;background:#f0f3f6;padding:1px 3px;border-radius:3px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#182230;color:#dce8f5;padding:14px;border-radius:7px}pre code{background:transparent;color:inherit;padding:0}blockquote{margin:12px 0;padding:10px 14px;border-left:3px solid var(--accent);background:var(--soft)}img{display:block;max-width:100%;height:auto;margin:12px auto}.toolbar{position:sticky;top:0;z-index:20;background:var(--nav);color:#fff;padding:11px 0}.toolbar-inner{display:flex;align-items:center;flex-wrap:wrap;gap:10px 18px;width:100%;max-width:var(--shell-max);margin:0 auto;padding:0 var(--shell-padding) 0 calc(var(--shell-padding) + var(--menu-inset))}.toolbar strong{min-width:0;overflow-wrap:anywhere}.toolbar a{white-space:nowrap;color:#fff}.toolbar strong{margin-right:auto}.toolbar .status{color:#b9c8da;font-size:10px}.layout{display:grid;grid-template-columns:220px minmax(0,1fr);gap:20px;max-width:var(--shell-max);margin:12px auto;padding:0 var(--shell-padding)}.toc{position:sticky;top:56px;align-self:start;max-height:calc(100vh - 76px);overflow:auto;padding:0 0 30px}.toc-search{width:100%;border:1px solid #ccd5e0;background:#fff;border-radius:7px;padding:8px 9px;margin-bottom:11px;font:inherit}.toc-group{margin:14px 0 5px;padding:0 10px;font-size:9px;font-weight:700;letter-spacing:.1em;color:#778494}.toc a[hidden]{display:none}.toc a{display:block;overflow-wrap:anywhere;padding:6px 8px;font-size:11px;line-height:1.35;color:#455162;border-left:2px solid transparent}.toc a:hover,.toc a.active{background:#fff;border-color:var(--accent);text-decoration:none}.layout>main{min-width:0}.page{width:100%;max-width:297mm;min-width:0;min-height:210mm;background:#fff;padding:9mm 12mm;display:flex;flex-direction:column;margin:0 0 24px;box-shadow:0 4px 20px #24314212;scroll-margin-top:68px}.cover{background:#142942;color:#fff;justify-content:space-between;padding:18mm}.cover .eyebrow{letter-spacing:.16em;font-size:11px;color:#9fc2ed}.cover h1{font-size:46px;max-width:820px;margin:34px 0 20px}.cover .lead{font-size:17px;color:#d2e1f4;max-width:760px}.stats{display:grid;grid-template-columns:repeat(5,1fr);gap:20px;border-top:1px solid #49607a;padding-top:24px}.stats b{display:block;font-size:25px}.stats span{color:#aec9ed;font-size:10px}.map{margin-top:28px;display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.map a{color:#dcecff;border:1px solid #496784;border-radius:7px;padding:10px}.map b,.map span{display:block}.map span{font-size:9px;color:#a9c2df}.doc-head{display:flex;gap:14px;padding-bottom:12px;margin-bottom:18px;border-bottom:2px solid var(--ink)}.doc-head .title{font-size:14px;font-weight:650}.doc-head .source{font-size:10px;color:var(--muted)}.spacer{flex:1}.chip{display:inline-flex;align-items:center;justify-content:center;align-self:center;flex-shrink:0;min-height:26px;font-size:9px;line-height:1.2;background:#eaf3ff;color:#145baa;padding:6px 10px;border-radius:999px;white-space:nowrap}.content{padding-bottom:26px}.footer{display:flex;gap:15px;border-top:1px solid var(--line);padding-top:10px;margin-top:auto;font-size:9px;color:var(--muted)}.footer .num{margin-left:auto}.no-results{display:none;color:var(--muted);padding:10px 8px}.no-results.show{display:block}.back-top{position:fixed;right:20px;bottom:20px;border:0;border-radius:50%;background:var(--nav);color:#fff;width:38px;height:38px;cursor:pointer}#revision th:first-child,#revision td:first-child{width:120px;min-width:120px;white-space:nowrap;overflow-wrap:normal}#revision th:nth-child(2),#revision td:nth-child(2){width:76px;min-width:76px;white-space:nowrap;overflow-wrap:normal}@media(max-width:900px){.layout{display:block}.toc{position:relative;top:auto;display:block;max-height:260px;margin-bottom:20px}.toolbar .status{display:none}.page{width:100%;min-height:0;padding:24px}.cover h1{font-size:36px}.stats,.map{grid-template-columns:repeat(2,1fr)}}.layout{display:grid;grid-template-columns:220px minmax(0,1fr);gap:20px;max-width:1410px;margin:12px auto;padding:0 16px}.toc{width:100%;padding:0 4px 30px}.toc-group{padding:0 8px}.toc a{padding:6px 8px;border-left:2px solid transparent}.page{margin-left:auto;margin-right:auto}.toolbar{padding:11px 0}.toolbar-inner{display:flex;align-items:center;flex-wrap:wrap;gap:10px 18px;width:100%;max-width:1410px;margin:0 auto;padding-left:30px;padding-right:16px}.toolbar-inner strong{min-width:0;overflow-wrap:anywhere}.toolbar-inner>a{white-space:nowrap}@media(max-width:1390px){.layout{display:block;max-width:none}.toc{position:static;display:flex;flex-wrap:wrap;gap:3px;max-height:none;margin-bottom:16px}.toc-search,.toc-group{flex-basis:100%}.toc a{width:auto;border:0;padding:4px 8px}.toolbar-inner{padding-left:28px}}@media(max-width:900px){.toolbar .status{display:none}}@media print{.toolbar,.toc,.back-top{display:none}.layout{display:block;margin:0;padding:0}.page{margin:0;box-shadow:none;break-after:page}body{background:#fff}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""


def navigation_title(stem: str, title: str) -> str:
    """Remove only a repeated file prefix; preserve meaning and lifecycle status."""
    label = title.replace("**", "").strip()
    for prefix in (stem + ".md", stem):
        for separator in (" — ", " – ", " - ", " · "):
            if label.startswith(prefix + separator):
                return label[len(prefix + separator):].strip()
    return label


def build_document(root: Path, args: argparse.Namespace) -> tuple[Path, Path, Path]:
    config = load_config(root)
    structure = kit_layout.read(root)
    for error in structure["errors"]:
        print(f"⚠️  구조 선언 오류 — 킷 표준 구조로 읽습니다: {error}", file=sys.stderr)
    layout = structure["layout"] if structure["source"] == "kit" else None
    groups, selected, omitted = discover(root, config, layout)
    docs_dir = root / "docs"
    docs_dir.mkdir(exist_ok=True)
    stem = str(config.get("output_stem") or "통합기획기준서")
    if any(char in stem for char in "/\\"):
        raise ValueError("output_stem에는 경로 구분자를 사용할 수 없습니다.")
    recent = previous_manifest(docs_dir, stem, "")
    version = args.version or config.get("working_version") or (recent or {}).get("version", "v0.1")
    version_key(version)
    version_path = docs_dir / f"{stem}_{version}.html"
    latest_path = version_path  # One HTML per working version; no duplicate latest file.
    manifest_path = docs_dir / f"{stem}_{version}.manifest.json"
    existing = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    legacy_frozen = bool(existing) and "frozen" not in existing and config.get("working_version") != version
    if existing.get("frozen") or legacy_frozen or version in config.get("frozen_versions", []):
        raise ValueError(f"{version}은 동결된 버전입니다. 사용자 요청 시 새 버전을 지정하세요.")
    changelog_path = docs_dir / CHANGELOG_NAME
    changelog = ensure_changelog(
        changelog_path, version, args.date, args.summary, args.author
    )

    documents = []
    aliases: dict[str, str] = {}
    for source in selected:
        relative = source.relative_to(root).as_posix()
        text = source.read_text(encoding="utf-8")
        body, metadata = strip_frontmatter(text)
        title = first_heading(text, source.stem)
        identifier = doc_id(relative)
        document = {
            "path": source,
            "relative": relative,
            "text": text,
            "body": body,
            "metadata": metadata,
            "title": title,
            "id": identifier,
            "sha256": digest(text),
        }
        documents.append(document)
        aliases[source.stem.lower()] = identifier
        aliases[relative.lower()] = identifier
        if metadata.get("name"):
            aliases[metadata["name"].lower()] = identifier

    title = str(config.get("title") or infer_title(root, documents))
    project_counts = counts(documents, layout)
    previous = previous_manifest(docs_dir, stem, version)
    delta = changes(previous, documents)
    renderer = MarkdownRenderer(root, aliases)
    by_path = {document["path"]: document for document in documents}

    toc_parts = ['<a href="#cover" data-target="cover" data-search="전체 개요">전체 개요</a>', '<a href="#revision" data-target="revision" data-search="개정 이력 형상관리">개정 이력</a>']
    pages = []
    page_number = 3
    for group in groups:
        toc_parts.append(f'<div class="toc-group">{html.escape(group["label"])}</div>')
        for source in group["files"]:
            document = by_path[source]
            labels = config.get("menu_labels", {})
            label = str(labels.get(document["relative"]) or labels.get(source.stem) or navigation_title(source.stem, document["title"]))
            if "폐기" in document["title"] and "폐기" not in label:
                label += " (폐기)"
            search = f'{source.stem} {document["title"]} {label} {group["label"]}'.lower()
            toc_parts.append(
                f'<a href="#{document["id"]}" data-target="{document["id"]}" data-search="{html.escape(search, quote=True)}">'
                f'{html.escape(label)}</a>'
            )
            pages.append(
                f'''<section class="page" id="{document["id"]}">
<header class="doc-head"><div><div class="title">{html.escape(document["title"])}</div><div class="source">{html.escape(document["relative"])}</div></div><span class="spacer"></span><span class="chip">{html.escape(group["label"])}</span></header>
<div class="content">{renderer.render(document["text"], source)}</div>
<footer class="footer"><a href="{quote(source.relative_to(docs_dir).as_posix())}">{html.escape(source.name)} 원본</a><span>{html.escape(title)} · {version}</span><span class="num">{page_number}</span></footer></section>'''
            )
            page_number += 1

    stats = [
        (project_counts["documents"], "통합 문서"),
        (project_counts["requirements"], "요건"),
        (project_counts["features"], "기능"),
        (project_counts["decisions"], "결정"),
        (project_counts["questions"], "질문"),
    ]
    cover = f'''<section class="page cover" id="cover"><div><p class="eyebrow">PLANNING REFERENCE</p><h1>{html.escape(title)}</h1><p class="lead">기획 단일 진실 문서를 한 파일에서 탐색하는 통합 열람본</p><p>작성일 {html.escape(args.date)} · 설계서 {html.escape(config.get("designspec_version", "—"))} 기준</p></div><div><div class="stats">{''.join(f'<div><b>{value}</b><span>{label}</span></div>' for value,label in stats)}</div><div class="map">{''.join(f'<a href="#{by_path[group["files"][0]]["id"]}"><b>{html.escape(group["label"])}</b><span>{html.escape(group["description"])}</span></a>' for group in groups)}</div></div></section>'''
    # Keep immutable version metadata internally; the review table displays dates only.
    revision_lines = []
    for line in changelog.splitlines():
        if line.startswith("|"):
            cells = line.split("|")
            line = "|" + "|".join(cells[2:5]) + "|"
            line = line.replace(" 기준일 ", " 변경일자 ")
        revision_lines.append(line)
    revision_display = "\n".join(revision_lines)
    revision_renderer = MarkdownRenderer(root, aliases)
    revision = f'''<section class="page" id="revision"><header class="doc-head"><div><div class="title">문서 개정 이력과 형상관리 기준</div><div class="source">docs/{CHANGELOG_NAME}</div></div><span class="spacer"></span><span class="chip">{version}</span></header><div class="content">{revision_renderer.render(revision_display, changelog_path)}</div><footer class="footer"><a href="{CHANGELOG_NAME}">개정 이력 원본</a><span>현재 작업본 갱신 · 요청 시 버전 동결</span><span class="num">2</span></footer></section>'''

    html_text = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} {version}</title><style>{build_css()}</style></head><body><header class="toolbar"><div class="toolbar-inner"><strong>{html.escape(title)} [{version}]</strong><span class="status">원본 {project_counts["documents"]}개 · {html.escape(args.date)}</span><a href="#revision">개정 이력</a><a href="#cover">표지</a></div></header><div class="layout"><nav class="toc" aria-label="문서 목차"><input class="toc-search" type="search" placeholder="검색" aria-label="검색">{''.join(toc_parts)}<p class="no-results">일치하는 문서가 없습니다.</p></nav><main>{cover}{revision}{''.join(pages)}</main></div><button class="back-top" type="button" aria-label="맨 위로">↑</button><script>
const links=[...document.querySelectorAll('.toc a[data-target]')],search=document.querySelector('.toc-search'),groups=[...document.querySelectorAll('.toc-group')],none=document.querySelector('.no-results');search.addEventListener('input',()=>{{const q=search.value.trim().toLowerCase();let n=0;links.forEach(a=>{{const show=!q||a.dataset.search.includes(q);a.hidden=!show;if(show)n++}});groups.forEach(g=>{{let x=g.nextElementSibling,show=false;while(x&&!x.classList.contains('toc-group')){{if(x.matches('a')&&!x.hidden)show=true;x=x.nextElementSibling}}g.hidden=!show}});none.classList.toggle('show',n===0)}});const observer=new IntersectionObserver(es=>{{const active=es.filter(e=>e.isIntersecting).sort((a,b)=>a.boundingClientRect.top-b.boundingClientRect.top)[0];if(active)links.forEach(a=>a.classList.toggle('active',a.dataset.target===active.target.id))}},{{rootMargin:'-64px 0px -70% 0px',threshold:.01}});document.querySelectorAll('.page').forEach(p=>observer.observe(p));document.querySelector('.back-top').onclick=()=>scrollTo({{top:0,behavior:'smooth'}});
</script></body></html>'''

    source_manifest = [
        {"path": document["relative"], "sha256": document["sha256"]}
        for document in documents
    ]
    manifest = {
        "schema_version": 1,
        "document": title,
        "version": version,
        "status": args.status,
        "baseline_date": args.date,
        "output": version_path.name,
        "frozen": args.freeze,
        "previous_version": (previous or {}).get("version"),
        "source_documents": source_manifest,
        "embedded_assets": sorted(renderer.assets.values(), key=lambda item: item["path"]),
        "changes": delta,
        "counts": project_counts,
        "omitted_config_entries": omitted,
        "changelog": {"path": f"docs/{CHANGELOG_NAME}", "sha256": digest(changelog)},
        "output_sha256": digest(html_text),
    }
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    # Validate presentation before publishing either the immutable file or latest alias.
    from baseline_presentation import validate_presentation
    validate_presentation(html_text, version, args.date, str(config.get("designspec_version", "—")), title=title)
    changelog_path.write_text(changelog, encoding="utf-8")
    version_path.write_text(html_text, encoding="utf-8")
    manifest_path.write_text(manifest_text, encoding="utf-8")
    verify_document(root, version)
    print(
        json.dumps(
            {
                "output": str(version_path.relative_to(root)),
                "manifest": str(manifest_path.relative_to(root)),
                "counts": project_counts,
                "changes": delta,
                "omitted": omitted,
            },
            ensure_ascii=False,
        )
    )
    return version_path, latest_path, manifest_path


class LinkCheck(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids: set[str] = set()
        self.anchors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(str(values["id"]))
        if tag == "a" and values.get("href", "").startswith("#"):
            self.anchors.append(str(values["href"])[1:])


def find_manifest(root: Path, version: str) -> Path:
    matches = list((root / "docs").glob(f"*_v{version.lstrip('v')}.manifest.json"))
    if len(matches) != 1:
        raise ValueError(f"{version} manifest를 하나로 특정할 수 없습니다: {len(matches)}개")
    return matches[0]


def verify_document(root: Path, version: str) -> None:
    manifest_path = find_manifest(root, version)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    version_path = manifest_path.parent / manifest["output"]
    latest_path = manifest_path.parent / manifest.get("latest", manifest["output"])
    errors = []
    if not version_path.is_file():
        errors.append(f"버전 파일 없음: {version_path}")
    else:
        content = version_path.read_bytes()
        if digest(content) != manifest["output_sha256"]:
            errors.append("버전 파일 해시 불일치")
        parser = LinkCheck()
        parser.feed(content.decode("utf-8"))
        missing = sorted(set(parser.anchors) - parser.ids)
        if missing:
            errors.append("내부 링크 대상 없음: " + ", ".join(missing))
    if version_path.is_file() and (
        not latest_path.is_file() or latest_path.read_bytes() != version_path.read_bytes()
    ):
        errors.append("최신본이 버전 고정본과 다름")
    for source in manifest["source_documents"]:
        path = safe_project_path(root, source["path"])
        if not path.is_file():
            errors.append(f"원문 없음: {source['path']}")
        elif digest(path.read_bytes()) != source["sha256"]:
            errors.append(f"원문 변경: {source['path']}")
    changelog = safe_project_path(root, manifest["changelog"]["path"])
    if not changelog.is_file() or digest(changelog.read_bytes()) != manifest["changelog"]["sha256"]:
        errors.append("개정 이력 변경 또는 누락")
    if errors:
        raise ValueError("검증 실패: " + "; ".join(errors))
    print(json.dumps({"verified": version, "documents": len(manifest["source_documents"])}, ensure_ascii=False))


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description="통합 기획 기준서 생성·검증")
    sub = cli.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("root", type=Path)
    build.add_argument("--version", help="최초 v0.1, 이후 현재 버전 유지. 버전 변경 요청 시에만 지정")
    build.add_argument("--freeze", action="store_true", help="명시적 배포·동결 요청 시에만 사용")
    build.add_argument("--date", required=True)
    build.add_argument("--summary", required=True)
    build.add_argument("--author", default="")
    build.add_argument("--status", default="draft", choices=["draft", "reviewed", "approved"])
    verify = sub.add_parser("verify")
    verify.add_argument("root", type=Path)
    verify.add_argument("--version", required=True)
    return cli


def main() -> int:
    args = parser().parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        raise ValueError(f"프로젝트 폴더가 없습니다: {root}")
    if args.command == "build":
        build_document(root, args)
    else:
        version_key(args.version)
        verify_document(root, args.version)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"오류: {error}", file=sys.stderr)
        raise SystemExit(1)
