import re


def find_phrase(text: str, phrase: str) -> tuple[int, int]:
    start = text.lower().find(phrase.lower())
    if start < 0:
        start = 0
    return start, start + len(phrase)


def sentence_segments(text: str) -> list[tuple[str, int, int]]:
    segments = []
    offset = 0
    for match in re.finditer(r"[^.!?]+(?:[.!?]+|$)", text):
        segment = match.group(0).strip()
        if segment:
            absolute_start = text.find(segment, offset)
            absolute_end = absolute_start + len(segment)
            segments.append((segment, absolute_start, absolute_end))
            offset = absolute_end
    return segments
