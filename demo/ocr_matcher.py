"""Book cover OCR candidate extraction, independent of font-size ranking.

This module deliberately returns multiple candidates. It does not claim to
identify the correct title/author from cover geometry alone.
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher


def _normalize(value: str) -> str:
    v = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return " ".join(re.sub(r"[^\w\s]", " ", v).split())


def _similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, _normalize(left), _normalize(right)).ratio()


def ocr_candidates(raw_results, image_height: int, max_titles=8, max_authors=8):
    """Return title/author options using text order, context and OCR scores.

    Unlike a largest-font heuristic, all readable locations can be candidates.
    Supports one- to four-line title fragments and multiple author positions.
    """
    height = max(1.0, float(image_height))
    lines = []
    for item in raw_results:
        if len(item) < 3:
            continue
        bbox, raw_text, raw_conf = item[:3]
        text = " ".join(str(raw_text or "").split()).strip()
        if not text or not any(c.isalpha() for c in text):
            continue
        try:
            ys = [float(point[1]) for point in bbox]
            xs = [float(point[0]) for point in bbox]
            y = (min(ys) + max(ys)) / (2 * height)
            x = (min(xs) + max(xs)) / 2
            conf = min(1.0, max(0.0, float(raw_conf)))
        except (TypeError, ValueError, IndexError):
            continue
        lines.append({"text": text, "y": y, "x": x, "conf": conf})
    lines.sort(key=lambda line: (line["y"], line["x"]))

    if not lines:
        return {"titles": [], "authors": [], "lines": []}

    title_options = {}
    author_options = {}
    penalty_words = {"publisher", "publishing", "press", "edition", "isbn", "volume", "copyright"}

    def insert(store, text, score):
        norm = _normalize(text)
        if not norm or len(norm) < 4:
            return
        old = store.get(norm)
        if old is None or score > old[0]:
            store[norm] = (score, text)

    # Contiguous OCR text blocks form candidate title phrases, including
    # multi-line titles regardless of their relative font height.
    for i, first in enumerate(lines):
        for span in range(1, 5):
            block = lines[i:i + span]
            if len(block) != span:
                break
            if any(block[j+1]["y"] - block[j]["y"] > 0.18 for j in range(span-1)):
                break
            candidate = " ".join(row["text"] for row in block)
            if len(candidate) > 105 or len(candidate) < 5:
                continue
            normalized = _normalize(candidate)
            if any(word in normalized.split() for word in penalty_words):
                continue
            conf = sum(row["conf"] for row in block) / span
            word_count = len(normalized.split())
            # Title location is a weak cue, not the sole decision criterion.
            position_bonus = 0.10 if first["y"] < 0.72 else 0
            word_bonus = 0.17 if 2 <= word_count <= 9 else 0.03
            coverage_bonus = 0.07 * min(span-1, 2)
            score = 0.56 * conf + word_bonus + position_bonus + coverage_bonus
            if re.search(r"\b(by|written by|edited by)\b", normalized):
                score -= 0.12
            insert(title_options, candidate, score)

    for row in lines:
        text = row["text"]
        # Explicit attribution is a useful cue wherever it appears.
        by_match = re.search(r"\bby\s+(.+)$", text, flags=re.I)
        if by_match:
            insert(author_options, by_match.group(1), 1.25 + .3 * row["conf"])
        normalized = _normalize(text)
        words = normalized.split()
        if (not 2 <= len(words) <= 5 or any(char.isdigit() for char in text)
                or "-" in text or ":" in text):
            continue
        if any(word in penalty_words for word in words):
            continue
        # Avoid confusing generic phrases with names whenever possible.
        generic = {"of", "the", "a", "an", "and", "or", "guide", "anthology", "novel"}
        generic_count = len(set(words) & generic)
        if generic_count:
            continue
        score = 0.53 * row["conf"] + (0.17 if row["y"] > 0.60 else 0.04)
        score += 0.25 if all(
            part and part[0].isupper() for part in text.split()
        ) else 0
        score -= 0.20 * generic_count
        insert(author_options, text, score)

    # Add adjacent short lines as possible two-line author names.
    for i in range(len(lines)-1):
        a, b = lines[i], lines[i+1]
        if b["y"] - a["y"] > 0.13:
            continue
        joined = f"{a['text']} {b['text']}"
        words = _normalize(joined).split()
        if (2 <= len(words) <= 4 and not any(char.isdigit() for char in joined)
            and not ({"of", "the", "or", "and", "a", "an", "guide", "anthology"} & set(words))
            and "-" not in joined):
            score = 0.40*(a["conf"]+b["conf"]) / 2 + (0.14 if b["y"] > 0.58 else 0.02)
            insert(author_options, joined, score)

    ranked_titles = [s for _, s in sorted(title_options.values(), reverse=True)]
    ranked_authors = [s for _, s in sorted(author_options.values(), reverse=True)]

    # Remove near-duplicate options while keeping both short and long titles.
    def dedup(values, limit):
        result = []
        for value in values:
            if any(_similarity(value, existing) > 0.94 for existing in result):
                continue
            result.append(value)
            if len(result) == limit:
                break
        return result

    return {
        "titles": dedup(ranked_titles, max_titles),
        "authors": dedup(ranked_authors, max_authors),
        "lines": [row["text"] for row in lines],
    }


def merge_ocr_results(first, second, image_height):
    """Merge two OCR passes without counting the same text twice."""
    merged = list(first)
    for bbox, text, confidence in second:
        try:
            y = sum(point[1] for point in bbox) / (len(bbox)*max(1, image_height))
        except (ValueError, ZeroDivisionError, TypeError):
            continue
        duplicates = []
        for i, (existing_box, existing_text, existing_conf) in enumerate(merged):
            old_y = sum(point[1] for point in existing_box) / (len(existing_box)*max(1, image_height))
            if abs(y-old_y) < 0.06 and _similarity(text, existing_text) > 0.85:
                duplicates.append(i)
        if not duplicates:
            merged.append((bbox, text, confidence))
        else:
            i = duplicates[0]
            if confidence > merged[i][2]:
                merged[i] = (bbox, text, confidence)
    return merged
