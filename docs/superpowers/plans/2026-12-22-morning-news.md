# 아침 뉴스 브리핑 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 매일 07:00 KST에 이슈 5개 브리핑을 GitHub Pages 정적 사이트로 자동 발행한다.

**Architecture:** 클라우드 예약 작업의 Claude가 `PROMPT.md` 지침대로 웹 검색 → `data/YYYY-MM-DD.json` 작성 → `python scripts/build.py` 실행(검증 + HTML 렌더) → commit/push. GitHub Pages가 저장소 루트를 서빙한다. 내용 생성(Claude)과 표현(스크립트)을 분리해, 형식 오류는 스크립트가 잡는다.

**Tech Stack:** Python 3 표준 라이브러리만(json, html, pathlib, unittest), 정적 HTML/CSS, GitHub Pages, Claude Code 클라우드 예약 작업.

**Spec:** `docs/superpowers/specs/2026-12-22-morning-news-design.md`

## Global Constraints
- 외부 의존성 없음(pip 설치 금지). 테스트는 `python -m unittest`.
- 모든 화면 문구 한국어. 모바일 우선(뷰포트 360px에서 가로 스크롤 없음).
- 주제 수: 정확히 5개 목표, 최소 3개 미만이면 빌드 실패.
- 시각 분류 키 고정: `conservative`(보수), `progressive`(진보), `wire`(통신·방송), `foreign`(해외).
- 날짜는 KST 기준 `YYYY-MM-DD`.
- 사실관계 항목에는 의견 금지, 모든 주제에 출처 링크 1개 이상.

## Review Focus
1. 기사 텍스트에 `<`, `&`, 따옴표가 있으면 → 그대로 글자로 보여야 함(HTML 이스케이프). Task 2 테스트.
2. 특정 시각의 기사가 없는 주제 → 그 칸만 생략, 빌드는 성공. Task 2 테스트.
3. 같은 날 두 번 실행 → 덮어쓰기, 아카이브 목록에 중복 없음. Task 2 테스트.
4. 출처 URL이 `http(s)://`가 아니면(예: `javascript:`) → 검증 실패. Task 1 테스트.
5. data 폴더에 JSON이 하나뿐인 첫날 → 이전/다음 링크 없이 정상 렌더. Task 2 테스트.

---

## File Structure
- `data/YYYY-MM-DD.json` — 하루치 브리핑 원본(Claude가 작성)
- `scripts/briefing.py` — `validate(data) -> list[str]` 스키마 검증
- `scripts/build.py` — 렌더링 + 사이트 생성 CLI
- `tests/test_briefing.py`, `tests/test_build.py`
- `assets/style.css` — 공용 스타일
- 생성물: `index.html`, `archive/YYYY-MM-DD.html`, `archive/index.html`
- `PROMPT.md` — 예약 작업이 매일 따르는 지침
- `.nojekyll`, `README.md`

### JSON 스키마 (모든 Task 공유)
```json
{
  "date": "2026-12-23",
  "topics": [
    {
      "title": "기준금리 동결",
      "category": "경제",
      "summary": "한 줄 요약",
      "why_it_matters": "왜 중요한가 1~2문장",
      "facts": ["한국은행은 23일 기준금리를 연 2.50%로 동결했다."],
      "perspectives": {
        "conservative": {"summary": "...", "points": ["주장1"], "framing": "강조점·표현·빠뜨린 정보", "sources": [{"outlet": "조선일보", "title": "...", "url": "https://..."}]},
        "progressive":  {"summary": "...", "sources": [...]},
        "wire":         {"summary": "...", "sources": [...]},
        "foreign":      {"summary": "...", "sources": [...]}
      },
      "analysis": "왜 중요한가 ...",
      "watch": ["다음 금통위 일정 ..."]
    }
  ]
}
```
`perspectives`의 키는 일부 생략 가능(최소 2개). `watch`, `points`, `framing`은 선택. `summary`, `why_it_matters` 필수.

렌더 규칙(참고 사례): 빠진 시각 → 블라인드스팟 배지("해외 언론 보도 없음"), 보수·진보 중 하나만 있으면 '편중 보도' 배지, 시각별 출처 수 막대, 날짜 일(day)이 짝수면 보수 먼저·홀수면 진보 먼저.

---

### Task 1: 스키마 검증 `scripts/briefing.py`

**Files:** Create `scripts/briefing.py`, `tests/test_briefing.py`, `tests/fixtures/sample.json`(위 스키마, 주제 5개, 완전한 예시)

**Interfaces:**
- Produces: `validate(data: dict) -> list[str]` — 오류 메시지 목록(빈 목록 = 유효). `load(path: Path) -> dict`.

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/test_briefing.py`:
  - `test_sample_is_valid`: `validate(load(sample)) == []`
  - `test_too_few_topics`: 주제 2개 → 오류에 `"주제"` 포함
  - `test_bad_date`: `"date": "2026/12/23"` → 오류 1개 이상
  - `test_unknown_perspective_key`: 키 `"left"` → 오류
  - `test_single_perspective`: 시각 1개뿐 → 오류(최소 2개)
  - `test_non_http_url`: `"url": "javascript:alert(1)"` → 오류
  - `test_missing_facts`: `facts: []` → 오류
- [ ] **Step 2:** `python -m unittest tests.test_briefing -v` → FAIL(ImportError)
- [ ] **Step 3:** `validate` 구현. 규칙: 날짜 `^\d{4}-\d{2}-\d{2}$`, 주제 3~5개, 각 주제 title/category/facts(1+)/analysis 필수, perspectives 키 ⊂ 고정 4개이고 2개 이상, 각 source의 url은 `http://` 또는 `https://`로 시작. 오류 메시지에 주제 번호 포함(`"주제 2: facts 비어 있음"`).
- [ ] **Step 4:** 같은 명령 → PASS
- [ ] **Step 5:** `git init`(최초), commit `feat: briefing schema validation`

### Task 2: 렌더러와 사이트 빌드 `scripts/build.py` + `assets/style.css`

**Files:** Create `scripts/build.py`, `assets/style.css`, `tests/test_build.py`

**Interfaces:**
- Consumes: `validate`, `load` (Task 1)
- Produces:
  - `render_day(data: dict, prev_date: str|None, next_date: str|None, asset_prefix: str) -> str`
  - `render_archive(dates: list[str]) -> str` (최신순)
  - `build_site(root: Path) -> list[str]` — `root/data/*.json` 전부 검증 후 `archive/<date>.html`, `archive/index.html`, `index.html`(최신 날짜) 작성. 생성 파일 경로 반환. 하나라도 검증 실패 시 `SystemExit(1)` + 오류 출력, 파일 미작성.
  - CLI: `python scripts/build.py [root]` (기본 저장소 루트)

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/test_build.py` (임시 디렉터리 사용):
  - `test_render_contains_all_topics`: 샘플 → 5개 제목 모두 포함, 라벨 `"사실관계"`, `"시각 비교"`, `"분석"` 포함
  - `test_escapes_html`: 제목 `"A<b>&\"B"` → 출력에 `A&lt;b&gt;&amp;` 포함, `<b>` 미포함
  - `test_missing_perspective_omitted`: `foreign` 없음 → `"해외"` 라벨 미포함, 예외 없음
  - `test_blindspot_badge`: foreign 없음 → `"해외 언론 보도 없음"` 포함
  - `test_order_rotates`: 날짜 22일 → 보수가 진보보다 먼저, 23일 → 진보가 먼저
  - `test_first_day_no_prev_link`: prev/next None → `"이전"`·`"다음"` 링크 없음
  - `test_build_rerun_no_duplicates`: 같은 날짜로 두 번 `build_site` → archive/index.html에 해당 날짜 링크 1회
  - `test_index_is_latest`: 데이터 2일치 → index.html에 최신 날짜 표시
  - `test_invalid_data_writes_nothing`: 잘못된 JSON 하나 → SystemExit, index.html 없음
- [ ] **Step 2:** `python -m unittest tests.test_build -v` → FAIL
- [ ] **Step 3:** 구현. 이스케이프는 `html.escape`. `index.html`은 asset_prefix `""`, 아카이브 페이지는 `"../"`. 페이지 순서: 헤더(날짜·요일, 이전/다음/목록 링크) → 주제 카드(분야 태그, 제목, 사실관계 목록, 시각 비교 4칸(보수/진보/통신·방송/해외, 각 요약+출처 링크 `target="_blank" rel="noopener"`), 분석, 앞으로 볼 점). `<meta name="viewport">` 포함.
- [ ] **Step 4:** `style.css` — 단일 열, 최대폭 720px, 시스템 한글 폰트, 시각 비교는 모바일 1열/넓은 화면 2열, 다크모드(`prefers-color-scheme`) 지원.
- [ ] **Step 5:** 같은 명령 → PASS. 샘플을 `data/`에 복사해 `python scripts/build.py` 실행 후 브라우저로 `index.html` 확인(360px 폭 가로 스크롤 없음).
- [ ] **Step 6:** commit `feat: static site renderer`

### Task 3: 예약 작업 지침 `PROMPT.md` + 실제 하루치 생성

**Files:** Create `PROMPT.md`, `README.md`, `.nojekyll`; 생성 `data/<오늘>.json` 및 HTML

**Interfaces:**
- Consumes: JSON 스키마, `python scripts/build.py`

- [ ] **Step 1:** `PROMPT.md` 작성. 담을 내용: (1) KST 오늘 날짜 확인, (2) 국내 주요 포털·언론 + 해외 통신사 검색으로 지난 24시간 이슈 후보 수집, 여러 매체가 공통으로 크게 다룬 순으로 5개 선정(분야 고정 없음), (3) 주제마다 보수(조선·중앙·동아 등)/진보(한겨레·경향 등)/통신·방송(연합·KBS 등)/해외(Reuters·AP·BBC 등) 기사를 실제로 찾아 읽고 요약, 못 찾은 시각은 생략, (4) 사실관계에는 기사 간 일치하는 사실만, 수치는 출처 확인된 것만, (5) 스키마대로 `data/<날짜>.json` 저장, (6) `python scripts/build.py` 통과할 때까지 수정, (7) `python -m unittest` 통과 확인, (8) `git add -A && git commit -m "briefing: <날짜>" && git push`.
- [ ] **Step 2:** 이 세션에서 `PROMPT.md`를 그대로 따라 오늘치 1회 생성 → build 성공, 사용자가 내용 검토.
- [ ] **Step 3:** commit `feat: daily briefing prompt + first issue`

### Task 4: GitHub 저장소·Pages·예약 작업 연결 (사용자 협조 필요)

- [ ] **Step 1:** 사용자: GitHub 계정 준비, 저장소 이름 결정(공개). `gh` 설치 여부는 사용자 선택(`winget install GitHub.cli` 또는 웹에서 생성).
- [ ] **Step 2:** remote 추가 후 push. Settings → Pages → Source: `main` / root. 
- [ ] **Step 3:** 확인: `https://<user>.github.io/<repo>/`에 오늘 브리핑이 뜸.
- [ ] **Step 4:** 사용자: claude.ai에 GitHub 연결. `/schedule` 스킬로 클라우드 예약 작업 생성 — 저장소 지정, cron `0 22 * * *`(UTC = 07:00 KST), 프롬프트 "`PROMPT.md`를 읽고 그대로 수행하라".
- [ ] **Step 5:** 즉시 1회 수동 실행 → 새 commit과 페이지 갱신 확인.
