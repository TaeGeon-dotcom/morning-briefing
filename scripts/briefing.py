"""하루치 브리핑 JSON 로드와 스키마 검증."""
import json
import re
from datetime import date as Date
from pathlib import Path

PERSPECTIVE_KEYS = ("conservative", "progressive", "wire", "foreign")
MIN_TOPICS, MAX_TOPICS = 3, 5
MIN_PERSPECTIVES = 2
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REQUIRED_TEXT = ("title", "category", "summary", "why_it_matters", "analysis")


def load(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _nonempty_str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def _optional_str_list(v, where: str, name: str) -> list[str]:
    """선택 필드: 키가 있다면 비어 있지 않은 문자열들의 리스트여야 한다."""
    if not isinstance(v, list) or not all(_nonempty_str(x) for x in v):
        return [f"{where}: {name}는 문자열 목록이어야 함 (없으면 키를 생략)"]
    return []


def _validate_source(src, where: str) -> list[str]:
    if not isinstance(src, dict):
        return [f"{where}: 출처 형식 오류"]
    errors = []
    for key in ("outlet", "url"):
        if not _nonempty_str(src.get(key)):
            errors.append(f"{where}: 출처 {key} 없음")
    url = src.get("url", "")
    if isinstance(url, str) and url and not url.startswith(("http://", "https://")):
        errors.append(f"{where}: 출처 url은 http(s)여야 함 ({url})")
    return errors


def _validate_topic(t, n: int) -> list[str]:
    where = f"주제 {n}"
    if not isinstance(t, dict):
        return [f"{where}: 형식 오류"]
    errors = [f"{where}: {k} 없음" for k in REQUIRED_TEXT if not _nonempty_str(t.get(k))]

    facts = t.get("facts")
    if not isinstance(facts, list) or not facts or not all(_nonempty_str(f) for f in facts):
        errors.append(f"{where}: facts는 비어 있지 않은 문자열 목록이어야 함")
    if "watch" in t:
        errors += _optional_str_list(t["watch"], where, "watch")

    persp = t.get("perspectives")
    if not isinstance(persp, dict):
        return errors + [f"{where}: perspectives 없음"]
    for key in persp:
        if key not in PERSPECTIVE_KEYS:
            errors.append(f"{where}: 알 수 없는 시각 '{key}'")
    known = [k for k in persp if k in PERSPECTIVE_KEYS]
    if len(known) < MIN_PERSPECTIVES:
        errors.append(f"{where}: 시각이 {MIN_PERSPECTIVES}개 이상 필요")
    for key in known:
        p = persp[key]
        pw = f"{where}/{key}"
        if not isinstance(p, dict):
            errors.append(f"{pw}: 값이 객체가 아님 — 기사를 못 찾았으면 키를 통째로 생략")
            continue
        if "points" in p:
            errors += _optional_str_list(p["points"], pw, "points")
        if "framing" in p and not _nonempty_str(p["framing"]):
            errors.append(f"{pw}: framing은 문자열이어야 함 (없으면 키를 생략)")
        if not _nonempty_str(p.get("summary")):
            errors.append(f"{pw}: summary 없음")
            continue
        sources = p.get("sources")
        if not isinstance(sources, list) or not sources:
            errors.append(f"{pw}: 출처 없음")
            continue
        for src in sources:
            errors += _validate_source(src, pw)
    return errors


def validate(data: dict) -> list[str]:
    """오류 메시지 목록을 돌려준다. 빈 목록이면 유효."""
    if not isinstance(data, dict):
        return ["최상위가 객체가 아님"]
    errors = []
    d = data.get("date")
    try:
        ok = isinstance(d, str) and bool(DATE_RE.match(d)) and Date.fromisoformat(d) is not None
    except ValueError:
        ok = False
    if not ok:
        errors.append(f"date 형식 오류: {d!r} (YYYY-MM-DD, 실제 날짜)")
    topics = data.get("topics")
    if not isinstance(topics, list) or not (MIN_TOPICS <= len(topics) <= MAX_TOPICS):
        count = len(topics) if isinstance(topics, list) else 0
        errors.append(f"주제 수 {count}개: {MIN_TOPICS}~{MAX_TOPICS}개여야 함")
        topics = topics if isinstance(topics, list) else []
    for n, t in enumerate(topics, 1):
        errors += _validate_topic(t, n)
    return errors
