from urllib.error import HTTPError

import scripts.translate_product_content as translator
from scripts.translate_product_content import SEPARATOR, make_batches, slugify


def test_make_batches_preserves_values_and_limit():
    values = ["abc", "defgh", "ijk"]
    batches = make_batches(values, len("abc") + len(SEPARATOR) + len("defgh"))

    assert [value for batch in batches for value in batch] == values
    assert batches == [["abc", "defgh"], ["ijk"]]


def test_slugify_is_localized_and_product_unique():
    assert slugify("Premium Living Room Sofa", 123, "en") == "premium-living-room-sofa-123"
    assert slugify("សាឡុងបន្ទប់ទទួលភ្ញៀវ", 123, "km") == "product-123"
    assert slugify("!!!", 7, "en") == "product-7"


def test_translate_batch_falls_back_to_mozhi_on_rate_limit(monkeypatch):
    def rate_limited(*_args):
        raise HTTPError("https://example.test", 429, "rate limited", None, None)

    monkeypatch.setattr(translator, "_request_translation", rate_limited)
    monkeypatch.setattr(translator, "_request_mozhi_translation", lambda *_args: ["សាឡុង"])

    assert translator.translate_batch("km", ["Ghế sofa"]) == {"Ghế sofa": "សាឡុង"}


def test_known_bad_machine_translation_uses_reviewed_override():
    source = "Bộ ghế sofa bed 1m7 GBL1 bật giường nằm vải nhung"

    assert "សាឡុង" in translator.translated({"km": {source: "English result"}}, "km", source)
