"""Find the product a photo belongs to from its file name: SKU.jpg, SKU-1.jpg, SKU_2.png."""
import re
import unicodedata
from collections import defaultdict
from typing import NamedTuple

# Longer numbers are dates or camera counters, not positions.
_NUMBERED = re.compile(r"(.+)[-_]([0-9]{1,3})", re.DOTALL)


class Match(NamedTuple):
    status: str  # matched, unmatched or ambiguous
    sku: str | None = None
    order: int = -1  # -1: the name has no number, so the photo comes first
    message: str = ""


def _clean(value: str) -> str:
    # File names copied from macOS are decomposed (NFD).
    return unicodedata.normalize("NFC", value).strip()


def match_names(names: list[str], skus: list[str]) -> list[Match]:
    exact = {}
    folded = defaultdict(list)
    for sku in skus:
        exact[_clean(sku)] = sku
        folded[_clean(sku).casefold()].append(sku)

    def find(value: str) -> list[str]:
        return [exact[value]] if value in exact else folded.get(value.casefold(), [])

    def match(name: str) -> Match:
        stem = _clean(name.rpartition(".")[0] or name)
        numbered = _NUMBERED.fullmatch(stem)
        base = find(numbered[1]) if numbered else []
        order = int(numbered[2]) if numbered else -1
        if stem in exact:
            other = f"Tên này cũng có thể là ảnh số {order} của SKU {', '.join(base)}." if base else ""
            return Match("matched", exact[stem], message=other)
        found = {sku: -1 for sku in find(stem)} | {sku: order for sku in base}
        if not found:
            return Match("unmatched", message="Không có sản phẩm nào mang SKU này.")
        if len(found) > 1:
            return Match("ambiguous", message=f"Có thể là ảnh của nhiều SKU: {', '.join(sorted(found))}.")
        [(sku, position)] = found.items()
        return Match("matched", sku, position)

    matches = [match(name) for name in names]
    places = defaultdict(list)
    for index, item in enumerate(matches):
        if item.status == "matched":
            places[item.sku, item.order].append(index)
    for (sku, _), indexes in places.items():
        if len(indexes) > 1:
            same = ", ".join(names[index] for index in indexes[:5])
            for index in indexes:
                matches[index] = Match("ambiguous", message=f"Nhiều file cùng một vị trí của SKU {sku}: {same}.")
    return matches
