#!/usr/bin/env python3
"""coach-status.py — 코치의 브리핑 기록(.planning/status.json) 작성기

왜 스크립트인가: 이 파일은 **세션 밖에서 읽히는 기록**이다. 코치가 매번 손으로 JSON 을 쓰면
형식이 흔들리고, 흔들리면 읽는 쪽이 "형식 문제"로 버린다. 필수 필드·값 범위·원자적 교체를
여기서 기계적으로 보장한다.

읽는 쪽이 누구인가 (2026-08 현재):
  · 다음 세션의 planning-coach — 마지막 브리핑 이후 무엇이 달라졌는지의 기준점. **이게 주 용도다.**
  · 외부 대시보드 — 이 킷에 포함돼 있지 않다. 있으면 읽고, 없으면 위 용도만으로 성립한다.
    (스키마는 그대로 두되, 없는 도구를 전제한 문장은 킷에 남기지 않는다.)

쓰는 주체는 planning-coach 하나다(불변식 4). 다른 도구는 이 파일을 쓰지 않는다.

사용:
  python3 scripts/coach-status.py \
      --stage screens --stage-reason "SCR 가 진행 중이고 FLOW 는 아직" \
      --next "ADMIN 셀프 검토해줘" --next-why "SCR 40개가 검토 전입니다" \
      --can-do "HOME 셀프 검토해줘" --can-do "화면설계서 뽑아줘" \
      --open-decisions 4 \
      --session-summary "요구사항 6건 정리"

  stage · next · can-do 중 **최소 하나**는 있어야 한다(전부 없으면 상대가 '쓸 수 없는 기록'으로 버린다).
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

SCHEMA_VERSION = 1
STAGES = ("definition", "requirements", "screens", "prototype", "delivery")
PLANNING = ".planning"

# 인계 버튼이 이 문구를 코치에게 그대로 되돌려 보낸다 → 명령형 완성 문장이어야 한다.
# 명사형("검토 필요")을 받으면 코치는 무슨 일인지 모른다. 완벽 판정은 불가하므로 경고만 한다.
IMPERATIVE_TAILS = ("해줘", "하자", "줘", "보자", "정리해", "만들어", "시작하자", "열자", "뽑아줘", "고쳐줘")


def looks_imperative(s: str) -> bool:
    t = s.strip().rstrip(".!?")
    return t.endswith(IMPERATIVE_TAILS)


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def kit_version(project: Path):
    """plugin.version 은 프로젝트의 구성 기록에서 가져온다(추측하지 않는다)."""
    f = project / PLANNING / "kit.json"
    if not f.is_file():
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("kitVersion")
    except (json.JSONDecodeError, OSError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="코치 브리핑 기록 작성")
    ap.add_argument("--project", default=".", help="프로젝트 루트 (기본: 현재 폴더)")
    ap.add_argument("--stage", choices=STAGES, help="지금 단계")
    ap.add_argument("--stage-reason", help="그 단계로 본 이유 한 문장")
    ap.add_argument("--next", dest="next_text", help="다음 할 일 — 사용자가 그대로 따라 말할 명령형 완성 문장")
    ap.add_argument("--next-why", help="그 일을 먼저 하는 이유")
    ap.add_argument("--can-do", action="append", default=[], help="지금 할 수 있는 것(반복 가능·명령형 문장)")
    ap.add_argument("--open-decisions", type=int, help="미결 결정 수")
    ap.add_argument("--session-summary", help="이번 세션에 한 일 요약")
    a = ap.parse_args()

    project = Path(a.project).resolve()

    if not (a.stage or a.next_text or a.can_do):
        print("✗ stage · next · can-do 중 최소 하나가 필요합니다 "
              "(셋 다 없으면 읽는 쪽이 '쓸 수 없는 기록'으로 버립니다)", file=sys.stderr)
        return 1

    data = {"schemaVersion": SCHEMA_VERSION, "recordedAt": now_iso()}

    if a.stage:
        data["stage"] = {"id": a.stage}
        if a.stage_reason:
            data["stage"]["reason"] = a.stage_reason

    if a.next_text:
        if not looks_imperative(a.next_text):
            print(f"  ⚠️  --next 가 명령형 완성 문장이 아닌 것 같습니다: {a.next_text!r}\n"
                  f"      인계 버튼이 이 문구를 그대로 코치에게 보냅니다 — '검토 필요' 대신 '검토해줘' 처럼 씁니다.",
                  file=sys.stderr)
        data["nextAction"] = {"userText": a.next_text}
        if a.next_why:
            data["nextAction"]["why"] = a.next_why

    if a.can_do:
        for c in a.can_do:
            if not looks_imperative(c):
                print(f"  ⚠️  --can-do 가 명령형 완성 문장이 아닌 것 같습니다: {c!r}", file=sys.stderr)
        data["canDoNow"] = a.can_do

    if a.open_decisions is not None:
        data["openDecisions"] = a.open_decisions

    if a.session_summary:
        data["session"] = {"endedAt": data["recordedAt"], "summary": a.session_summary}

    ver = kit_version(project)
    if ver:
        data["plugin"] = {"name": "planning-kit", "version": ver}

    d = project / PLANNING
    d.mkdir(parents=True, exist_ok=True)
    f = d / "status.json"
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(f)  # 원자적 교체 — 읽는 쪽이 반쪽 파일을 보지 않는다

    print(f"✓ {PLANNING}/status.json 기록 (stage={a.stage or '-'} · canDoNow={len(a.can_do)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
