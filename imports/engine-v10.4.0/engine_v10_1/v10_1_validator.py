"""Engine V10.1.0 — Series Continuity, Card-Count & Forbidden-Glyph Gate Validator."""
import re
from typing import Dict, List

FORBIDDEN_GLYPHS = set("✗✕⁵⁻⁶¹²³⁴⁷⁸⁹⁰")
ZH_NUM_MAP = {"两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}

def check_forbidden_glyphs(texts: List[str]) -> List[str]:
    bad = []
    for t in texts:
        found = sorted(set(t) & FORBIDDEN_GLYPHS)
        if found:
            bad.append(f"Forbidden glyph(s) {found} in: {t[:40]}")
    return bad

def validate_card_count_consistency(title: str, cards: List[dict]) -> List[str]:
    """Catches EP14-style bug where title promises '四项必检' but only 3 cards are rendered."""
    issues = []
    m = re.search(r"([两二三四五六]|\d+)\s*(?:项|步|条|大|张|个)", title)
    if m:
        raw = m.group(1)
        expected = int(raw) if raw.isdigit() else ZH_NUM_MAP[raw]
        if len(cards) != expected:
            issues.append(f"Card count mismatch: title '{title}' promises {expected}, got {len(cards)}.")
    return issues

def validate_series_continuity(episode_meta: Dict) -> List[str]:
    """Catches EP10/12/13/15-style template copy-paste bugs (wrong total episodes or broken next-ep hook)."""
    issues = []
    ep = int(episode_meta["episode_num"])
    total = int(episode_meta["total_episodes"])
    all_text = " ".join(episode_meta.get("all_texts", []))
    outro_text = episode_meta.get("outro_text", "")

    # 1. Check any "X 集" / "X集" mention does not contradict total_episodes (e.g. '12 集' or '6 集' in a 15-ep series)
    for m in re.finditer(r"(?:全套|共|Modbus)\s*(\d+)\s*集", all_text):
        mentioned = int(m.group(1))
        if mentioned != total:
            issues.append(f"Series count mismatch in EP{ep:02d}: text mentions '{m.group(0)}' but total_episodes={total}.")

    # 2. Non-final episodes MUST NOT say '全套完结' or '全通关'
    if ep < total:
        if re.search(r"(全套完结|全通关|最后一集)", all_text):
            issues.append(f"Premature finale text in EP{ep:02d}/{total}: found finale wording before final episode.")
        expected_next = episode_meta.get("expected_next_keyword")
        if expected_next and expected_next not in outro_text:
            issues.append(f"Outro hook mismatch in EP{ep:02d}: expected next-episode keyword '{expected_next}' in '{outro_text}'.")
    return issues
