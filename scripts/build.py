"""data/*.json → 정적 HTML 사이트 생성.

사용법: python scripts/build.py [저장소 루트]
"""
import sys
from datetime import date as Date
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefing import PERSPECTIVE_KEYS, load, validate  # noqa: E402

SITE_TITLE = "아침 브리핑"
LABELS = {
    "conservative": "보수 언론",
    "progressive": "진보 언론",
    "wire": "통신·방송",
    "foreign": "해외 언론",
}
WEEKDAYS = "월화수목금토일"


def e(text) -> str:
    return escape(str(text), quote=True)


def korean_date(iso: str) -> str:
    d = Date.fromisoformat(iso)
    return f"{d.year}년 {d.month}월 {d.day}일 ({WEEKDAYS[d.weekday()]})"


def perspective_order(iso: str) -> list[str]:
    """AllSides식 순서 교대: 짝수 날은 보수 먼저, 홀수 날은 진보 먼저."""
    first = ("conservative", "progressive") if Date.fromisoformat(iso).day % 2 == 0 \
        else ("progressive", "conservative")
    return [*first, "wire", "foreign"]


def _page(title: str, body: str, prefix: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@700&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="{prefix}assets/style.css">
</head>
<body>
{body}
</body>
</html>
"""


def _badges(persp: dict) -> str:
    out = []
    present = [k for k in PERSPECTIVE_KEYS if k in persp]
    sides = [k for k in ("conservative", "progressive") if k in persp]
    if len(sides) == 1:
        out.append(f'<span class="badge badge-lopsided">편중 보도 · {e(LABELS[sides[0]])} 중심</span>')
    for k in PERSPECTIVE_KEYS:
        if k not in present:
            out.append(f'<span class="badge badge-blind">{e(LABELS[k])} 보도 없음</span>')
    return "".join(out)


def _coverage(persp: dict, order: list[str]) -> str:
    counts = {k: len(persp[k]["sources"]) for k in order if k in persp}
    total = sum(counts.values()) or 1
    segs = "".join(
        f'<span class="seg seg-{k}" style="flex:{n}" title="{e(LABELS[k])} {n}건"></span>'
        for k, n in counts.items())
    legend = " ".join(f'<span><i class="dot dot-{k}"></i>{e(LABELS[k])} {n}</span>' for k, n in counts.items())
    return (f'<div class="coverage" aria-label="성향별 참고 기사 수 (총 {total}건)">'
            f'<div class="bar">{segs}</div><div class="legend">{legend}</div></div>')


def _perspective_card(key: str, p: dict) -> str:
    points = "".join(f"<li>{e(x)}</li>" for x in p.get("points", []) if x)
    framing = (f'<p class="framing"><b>강조점·표현</b> {e(p["framing"])}</p>'
               if p.get("framing") else "")
    sources = "".join(
        f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener">'
        f'<b>{e(s["outlet"])}</b> {e(s.get("title", ""))}</a></li>'
        for s in p["sources"])
    return (f'<div class="persp persp-{key}">'
            f'<h4 class="persp-label">{e(LABELS[key])}</h4>'
            f'<p>{e(p["summary"])}</p>'
            f'{f"<ul class=points>{points}</ul>" if points else ""}'
            f'{framing}<ul class="sources">{sources}</ul></div>')


def _topic(t: dict, n: int, order: list[str]) -> str:
    persp = t["perspectives"]
    facts = "".join(f"<li>{e(f)}</li>" for f in t["facts"] if f)
    cards = "".join(_perspective_card(k, persp[k]) for k in order if k in persp)
    watch = "".join(f"<li>{e(w)}</li>" for w in t.get("watch", []) if w)
    watch_html = f'<h4>앞으로 볼 점</h4><ul class="watch">{watch}</ul>' if watch else ""
    return f"""<article class="topic" id="t{n}">
<header class="topic-head">
<div class="meta"><span class="num">{n:02d}</span><span class="tag">{e(t["category"])}</span>{_badges(persp)}</div>
<h2>{e(t["title"])}</h2>
<p class="summary">{e(t["summary"])}</p>
</header>
<section class="why"><h3>왜 중요한가</h3><p>{e(t["why_it_matters"])}</p></section>
<section class="facts"><h3>사실관계</h3><ul>{facts}</ul></section>
<section class="perspectives"><h3>시각 비교</h3>{_coverage(persp, order)}<div class="grid">{cards}</div></section>
<section class="analysis"><h3>분석</h3><p>{e(t["analysis"])}</p>{watch_html}</section>
</article>"""


def render_day(data: dict, prev_date: str | None, next_date: str | None, asset_prefix: str) -> str:
    iso = data["date"]
    order = perspective_order(iso)
    arch = f"{asset_prefix}archive/"
    nav = []
    if prev_date:
        nav.append(f'<a href="{arch}{e(prev_date)}.html">← 이전</a>')
    nav.append(f'<a href="{arch}index.html">지난 브리핑</a>')
    if next_date:
        nav.append(f'<a href="{arch}{e(next_date)}.html">다음 →</a>')
    toc = "".join(
        f'<li><a href="#t{n}"><span class="tag">{e(t["category"])}</span>{e(t["title"])}</a></li>'
        for n, t in enumerate(data["topics"], 1))
    topics = "\n".join(_topic(t, n, order) for n, t in enumerate(data["topics"], 1))
    body = f"""<header class="masthead">
<p class="kicker">{SITE_TITLE}</p>
<h1>{korean_date(iso)}</h1>
<nav class="daynav">{"".join(nav)}</nav>
</header>
<main>
<section class="toc"><h2>오늘의 이슈 {len(data["topics"])}</h2><ol>{toc}</ol></section>
{topics}
</main>
<footer class="foot"><p>Claude가 여러 언론 보도를 모아 정리했습니다. 시각 분류는 참고용입니다. '보도 없음'은 해당 성향 기사를 이번 수집에서 찾지 못했다는 뜻입니다. 중요한 판단 전에는 원문 기사를 확인하세요.</p></footer>"""
    return _page(f"{SITE_TITLE} · {korean_date(iso)}", body, asset_prefix)


def render_archive(dates: list[str]) -> str:
    items = "".join(
        f'<li><a href="{e(d)}.html">{korean_date(d)}</a></li>'
        for d in sorted(dates, reverse=True))
    body = f"""<header class="masthead">
<p class="kicker">{SITE_TITLE}</p>
<h1>지난 브리핑</h1>
<nav class="daynav"><a href="../index.html">오늘 브리핑</a></nav>
</header>
<main><ol class="archive">{items}</ol></main>"""
    return _page(f"{SITE_TITLE} · 지난 브리핑", body, "../")


def build_site(root: Path) -> list[str]:
    root = Path(root)
    files = sorted((root / "data").glob("*.json"))
    days, errors = [], []
    for f in files:
        try:
            data = load(f)
        except ValueError as ex:
            errors.append(f"{f.name}: JSON 파싱 실패 ({ex})")
            continue
        errs = validate(data)
        if not errs and data["date"] != f.stem:
            errs = [f"파일 이름과 date 불일치 ({data['date']})"]
        errors += [f"{f.name}: {x}" for x in errs]
        days.append(data)
    if not files:
        errors.append("data/ 폴더에 JSON이 없음")
    if errors:
        print("빌드 실패:", *errors, sep="\n  ", file=sys.stderr)
        raise SystemExit(1)

    days.sort(key=lambda d: d["date"])
    dates = [d["date"] for d in days]
    (root / "archive").mkdir(exist_ok=True)
    written = []
    for i, d in enumerate(days):
        prev_d = dates[i - 1] if i > 0 else None
        next_d = dates[i + 1] if i + 1 < len(dates) else None
        path = root / "archive" / f"{d['date']}.html"
        path.write_text(render_day(d, prev_d, next_d, "../"), encoding="utf-8")
        written.append(str(path))
    latest_prev = dates[-2] if len(dates) > 1 else None
    (root / "index.html").write_text(render_day(days[-1], latest_prev, None, ""), encoding="utf-8")
    (root / "archive" / "index.html").write_text(render_archive(dates), encoding="utf-8")
    written += [str(root / "index.html"), str(root / "archive" / "index.html")]
    return written


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    for p in build_site(target):
        print("작성:", p)
