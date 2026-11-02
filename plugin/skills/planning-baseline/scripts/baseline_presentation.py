"""Project-owned presentation contract for the integrated planning reference."""
import re
from html import escape
from pathlib import Path


def validate_presentation(source: str, version: str, date: str, designspec_version: str, title: str = '프로젝트 통합 기획 기준서') -> None:
    title = escape(title)
    required = {
        '헤더 제목·버전': f'<strong>{title} [{escape(version)}]</strong>',
        '표지 제목': f'<h1>{title}</h1>',
        '표지 영문': '<p class="eyebrow">PLANNING REFERENCE</p>',
        '표지 설명': '<p class="lead">기획 단일 진실 문서를 한 파일에서 탐색하는 통합 열람본</p>',
        '작성일·설계서 기준': f'<p>작성일 {escape(date)} · 설계서 {escape(designspec_version)} 기준</p>',
        '검색 안내': 'placeholder="검색" aria-label="검색"',
        'GNB 내부 컨테이너': '<div class="toolbar-inner">',
        '공통 반응형 폭': 'max-width:1410px;margin:0 auto;padding-left:30px;padding-right:16px',
        'GNB 메뉴 시작선': '.toolbar-inner{padding-left:28px}',
        '메뉴 검색 숨김': '.toc a[hidden]{display:none}',
        'LNB 내부 여백': 'overflow:auto;padding:0 0 30px',
        '메뉴 그룹 텍스트 정렬': '.toc-group{margin:14px 0 5px;padding:0 10px',
        '배지 중앙 정렬': '.chip{display:inline-flex;align-items:center;justify-content:center;align-self:center;',
        '배지 크기': 'min-height:26px;font-size:9px;line-height:1.2;',
        '날짜 한 줄': '#revision th:first-child,#revision td:first-child{width:120px;min-width:120px;white-space:nowrap;overflow-wrap:normal}',
        '상태 한 줄': '#revision th:nth-child(2),#revision td:nth-child(2){width:76px;min-width:76px;white-space:nowrap;overflow-wrap:normal}',
    }
    errors = [label for label, fragment in required.items() if fragment not in source]
    revision = re.search(r'<section[^>]+id="revision"[\s\S]*?</section>', source)
    table = re.search(r'<table[^>]*>([\s\S]*?)</table>', revision.group(0)) if revision else None
    headers = re.findall(r'<th(?:\s[^>]*)?>(.*?)</th>', table.group(1), re.S) if table else []
    if headers != ['변경일자', '상태', '주요 변경 내용']:
        errors.append('개정이력 3열 구성')
    if table:
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>', table.group(1), re.S):
            if len(re.findall(r'<t[hd](?:\s[^>]*)?>', row)) != 3:
                errors.append('개정이력 행 컬럼 수')
                break
    if errors:
        raise ValueError('통합 기준서 표시 규칙 위반: ' + ', '.join(errors))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('html', type=Path)
    parser.add_argument('--title', required=True)
    parser.add_argument('--version', required=True)
    parser.add_argument('--date', required=True)
    parser.add_argument('--designspec-version', required=True)
    args = parser.parse_args()
    validate_presentation(args.html.read_text(), args.version, args.date, args.designspec_version, title=args.title)
    print('PASS 통합 기준서 디자인·문구 보존')
