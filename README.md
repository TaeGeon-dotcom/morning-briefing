# 아침 브리핑

매일 아침 07:00(KST) 그날 가장 이슈인 주제 5개를 **사실관계 · 언론 성향별 시각 · 분석**으로 정리해 GitHub Pages에 발행합니다.

- 작성: Claude Code 클라우드 예약 작업이 [PROMPT.md](PROMPT.md)를 따라 `data/YYYY-MM-DD.json`을 씁니다.
- 생성: `python scripts/build.py` → `index.html`, `archive/`
- 테스트: `python -m unittest discover -s tests -t .`

참고한 사례: Ground News(블라인드스팟), AllSides(비교 순서 교대, 편중 보도 표시), Tangle(시각과 분석 분리), 다시 스탠드(강조점·표현 비교).
