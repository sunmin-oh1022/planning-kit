# python-auth-sample 입력 계약

JSON 필드: repo, baseline, ref, component, repo_id, owner, criterion_ids, files, id, revision, mappings, run_tests, timeout_seconds. 선택 필드는 dependencies 하나다. 다른 필드는 추가하지 않는다.

- repo: 깨끗한 샘플 Git 루트 절대 경로. baseline: 협업 건에서 고정한 기획 JSON의 실제 절대 경로.
- ref: baseline 원본의 project_id/id/revision과 kind="Baseline", 원본 바이트 SHA-256인 content_hash. 기획 이름의 A/B와 revision 숫자를 혼동하지 않는다. 내용을 확인하여 읽고 추측하지 않는다.
- repo_id/owner: 사용자가 지정한 저장소 별칭·보고 책임자. 이름은 인증 정보가 아니다.
- id/revision: 보고 ID 문자열·1 이상 정수. 재보고는 같은 ID, 더 높은 개정.
- run_tests: boolean. timeout_seconds: 양의 정수, 샘플 기본 5초.
- files와 criterion_ids는 중복 없는 배열. mappings는 아래 객체 배열.

서버:
```json
{
  "component": "server",
  "files": ["policy.py", "test_policy.py"],
  "criterion_ids": ["AUTH-ATTEMPTS", "AUTH-LOCK-MINUTES"],
  "mappings": [
    {"criterion_id":"AUTH-ATTEMPTS","path":"policy.py","symbol":"ATTEMPTS","value_type":"integer","unit":"attempts"},
    {"criterion_id":"AUTH-LOCK-MINUTES","path":"policy.py","symbol":"LOCK_MINUTES","value_type":"integer","unit":"minutes"}
  ]
}
```

클라이언트:
```json
{
  "component": "client",
  "files": ["display.py", "test_display.py"],
  "criterion_ids": ["AUTH-CLIENT-DISPLAY"],
  "mappings": [
    {"criterion_id":"AUTH-CLIENT-DISPLAY","path":"display.py","symbol":"DISPLAY_SOURCE","value_type":"string","unit":null}
  ]
}
```

위 예시는 부분 객체다. 실제 소스에 같은 기호가 있는지 읽어 확인하며 값은 보고 실행부가 AST로 관찰한다. 임의로 관찰값·테스트 통과를 JSON에 써넣지 않는다. 수식 등 관찰할 수 없는 값은 unavailable로 남는다.

알려진 의존관계가 있다면 근거와 함께 보존한다. client 샘플의 server.unlock_at 의존성은 외부 기호 미확인으로 기록한다. 아래 선언의 declared_by는 실제 입력 책임자로 바꾸고, source-1이 display.py의 근거인지 files 순서를 유지해 확인한다.

```json
{
  "from_ref":{"component":"client"},
  "relation":"depends_on",
  "declared_by":"입력 책임자",
  "evidence_refs":["source-1"],
  "target_kind":"external_symbol",
  "target_ref":{"external_symbol":"server.unlock_at"},
  "resolution_status":"unresolved",
  "resolution_evidence":null
}
```

이 객체를 dependencies 배열에 넣는다. 의존관계 생략은 영향 없음의 증거가 아니다. unresolved를 추정으로 resolved로 바꾸지 않는다.

실행부는 [runtime-provenance.json](runtime-provenance.json)에 기록한 Releasekit Collaboration 원본의 해시 고정 사본이다. 수정 시 원본 tools/code-report와 함께 검수하고 사본·해시를 갱신한다. 네트워크 의존 패키지 설치는 필요 없다.
