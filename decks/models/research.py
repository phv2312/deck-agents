import json
import re
from typing import NamedTuple

from decks.models.plan import PlannedSlideInput

_URL = re.compile(r"https?://[^\s,;()\[\]<>\"'*]+")
_ARXIV_ID = re.compile(
    r"(?:arxiv(?:\.org/(?:abs|html|pdf)/|:\s*))(\d{4}\.\d{4,5})(?:v\d+)?", re.IGNORECASE
)
# Thousands with decimals, then grouped thousands, then a plain or decimal number.
_NUMBER = re.compile(
    r"(?<![\d.,])"
    r"(?P<digits>\d{1,3}(?:,\d{3})+\.\d+|\d{1,3}(?:\.\d{3})+,\d+|\d+(?:[.,]\d+)*)"
    r"(?P<unit>\s?(?:%|x\b|×|[KMBT]\b|ms\b|s\b|giây))?"
)
_SCALES = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}


class _Number(NamedTuple):
    token: str
    unit: str
    values: frozenset[float]

    @property
    def is_timing(self) -> bool:
        return self.unit in ("s", "ms", "giây")


class ResearchNotes:
    """The research file of a project."""

    def __init__(self, text: str) -> None:
        self.text = text

    def unbacked_numbers(self, slide: PlannedSlideInput) -> list[str]:
        """Numbers of a slide that cites this file, but that the file does not have.

        A slide with another source has its figures from the user, so it has none. A number
        that the file has can still be in a wrong context.
        """
        if not self._cited_by(slide.content.source or ""):
            return []
        known = {value for number in self._numbers(self.text) for value in number.values}
        content = slide.content
        shown = content.model_dump(exclude={"image", "motion", "series"})
        facts = self._numbers(f"{slide.title} {json.dumps(shown, ensure_ascii=False)}")
        # An animation step also says how long it takes, which is no fact.
        facts += [
            number
            for number in self._numbers(" | ".join(content.motion))
            if not number.is_timing and (number.token, number.unit) != ("100", "%")
        ]
        # One digit alone is mostly a count or a name, such as "task 2".
        unbacked = [
            f"{number.token}{number.unit}"
            for number in facts
            if (len(number.token) > 1 or number.unit) and not number.values & known
        ]
        unbacked += [
            f"{value:g}"
            for series in content.series
            for value in series.values
            if value not in known
        ]
        return unbacked

    def _cited_by(self, source: str) -> bool:
        lowered = source.lower()
        if set(_ARXIV_ID.findall(lowered)) & set(_ARXIV_ID.findall(self.text.lower())):
            return True
        pages = {
            url.split("://", 1)[1].removeprefix("www.").rstrip("/.:")
            for url in _URL.findall(self.text.lower())
        }
        return any(page in lowered for page in pages)

    @staticmethod
    def _numbers(text: str) -> list[_Number]:
        """Each number of a text, with the values that its separators and unit allow."""
        # An address and an arXiv id are names, not figures.
        written = _ARXIV_ID.sub("", _URL.sub("", text))
        found = []
        for match in _NUMBER.finditer(written):
            token, unit = match["digits"], (match["unit"] or "").strip()
            values = set()
            if re.fullmatch(r"\d+(?:[.,]\d+)?", token):
                values.add(float(token.replace(",", ".")))
            if re.fullmatch(r"\d{1,3}([.,])\d{3}(?:\1\d{3})*", token):
                values.add(float(re.sub(r"[.,]", "", token)))
            if re.fullmatch(r"\d{1,3}(?:,\d{3})+\.\d+", token):
                values.add(float(token.replace(",", "")))
            if re.fullmatch(r"\d{1,3}(?:\.\d{3})+,\d+", token):
                values.add(float(token.replace(".", "").replace(",", ".")))
            if scale := _SCALES.get(unit):
                values = {round(value * scale, 6) for value in values}
            if values:
                found.append(_Number(token, unit, frozenset(values)))
        return found
