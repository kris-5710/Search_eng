import re
import unicodedata


_WORD_PATTERN = re.compile(r"[^\w]+", re.UNICODE)


def normalize_text(value: str) -> str:
    if not isinstance(value, str):
        return ""
    value = unicodedata.normalize("NFKC", value)
    value = value.lower().strip()
    value = re.sub(r"\bfile\s*:", "", value)
    value = value.replace("_", " ")
    value = _WORD_PATTERN.sub(" ", value)
    return " ".join(value.split())


def normalized_words(value: str) -> set[str]:
    return set(normalize_text(value).split())


def text_relevance_score(
    query: str,
    title: str,
    description: str | None = None,
) -> int:
    normalized_query = normalize_text(query)
    normalized_title = normalize_text(title)
    normalized_description = normalize_text(description or "")

    if not normalized_query or not normalized_title:
        return 0

    query_words = normalized_words(normalized_query)
    title_words = normalized_words(normalized_title)
    score = 0

    if normalized_title == normalized_query:
        score += 100
    elif normalized_title.startswith(normalized_query):
        score += 80
    elif query_words and query_words.issubset(title_words):
        score += 70
    elif normalized_query in normalized_title:
        score += 50

    if normalized_description:
        description_words = normalized_words(normalized_description)
        if normalized_query in normalized_description:
            score += 20
        elif query_words and query_words.issubset(description_words):
            score += 15

    return score
