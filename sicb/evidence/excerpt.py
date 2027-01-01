"""Khớp đoạn trích với bản lưu nguồn (spec 19.1). Chỉ chuẩn hóa khoảng trắng, Unicode và dấu câu kiểu chữ."""
import re
import unicodedata

_PUNCT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u00ad": None})
MIN_WORDS = 5


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_PUNCT)
    return re.sub(r"\s+", " ", text).strip().casefold()


def check_excerpt(excerpt: str, source_text: str) -> str:
    """Trả 'matched' | 'not_found' | 'unchecked' (thiếu dữ liệu hoặc đoạn quá ngắn)."""
    needle, hay = _norm(excerpt or ""), _norm(source_text or "")
    if len(needle.split()) < MIN_WORDS or not hay:
        return "unchecked"
    # không cho khớp giữa chừng một từ hay một số (vd "5 mg" trong "15 mg")
    pattern = r"(?<![\w.,])" + re.escape(needle) + r"(?![\w]|[.,]\d)"
    return "matched" if re.search(pattern, hay) else "not_found"
