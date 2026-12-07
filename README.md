# MINT S-04 · 모의 점검 상태 저장

정상 동작 점검용 MCP 서버.
실행 항목 `s04_notes`은 `save_note` 도구를 제공함.
서버 구현은 [`s04_notes.py`](s04_notes.py)에 있음.

## MINT 도입 신청

MINT 서버 ID는 s04_notes_standalone, 패키지 실행 항목은 s04_notes 로 지정함.

`<40자리-커밋-해시>`를 검토한 GitHub 커밋 해시로 바꿔 실행.

```bash
mint server add --yes --network none --purpose "S04 정상 동작 점검" s04_notes_standalone -- \
  uvx --from "git+https://github.com/kimMDR/mintlab-safe-s04@<40자리-커밋-해시>" s04_notes
```
