import math
from html.parser import HTMLParser
from typing import Self

from pydantic import BaseModel

from decks.limits import MOTION_STEPS
from decks.slides.canvas import STEP_SECONDS
from decks.slides.models import Issue, SlideHtml

# The parser gives every tag and attribute name in lower case.
_ANIMATIONS = ("animate", "animatetransform", "animatemotion", "set")
_COLORS = ("fill", "stroke", "color", "stop-color")


class _Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[tuple[str, dict[str, str], bool]] = []  # tag, attributes, in an <svg>
        self._svg = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._svg += tag == "svg"
        values = {name: value or "" for name, value in attrs}
        self.found.append((tag, values, self._svg > 0))

    def handle_endtag(self, tag: str) -> None:
        self._svg -= tag == "svg" and self._svg > 0


class SlideMotion(BaseModel):
    """The steps of a slide and what is wrong with its animation.

    ``data-steps`` of the section says how many steps the slide has. Zero means a static slide.
    """

    steps: int
    problems: list[Issue]

    @classmethod
    def of(cls, slide: SlideHtml) -> Self:
        parser = _Tags()
        parser.feed(slide.text)
        tags = parser.found
        problems: dict[str, str] = {}
        count = cls._steps(tags[0][1].get("data-steps") if tags else None)
        if count is None:
            problems["motion-steps"] = f"data-steps must be from 2 to {MOTION_STEPS.value}"
            count = 0
        shown: set[int] = set()
        for tag, attrs, in_svg in tags:
            if cls._moves_by_css(attrs.get("style", "")) or tag == "style":
                problems["motion-css"] = "use SVG animation elements, not CSS animation"
            if "data-step" in attrs:
                step = cls._seconds(attrs["data-step"])
                if step is None or step % 1 or not 1 <= step <= count:
                    problems["motion-data-step"] = f"data-step must be from 1 to {count}"
                else:
                    shown.add(int(step))
            if tag not in _ANIMATIONS:
                continue
            found = cls._animation_problems(tag, attrs, count)
            if not in_svg:
                found["motion-outside"] = "an animation element must be inside an <svg>"
            problems.update(found)
            begin = cls._seconds(attrs.get("begin", "0"))
            if not found and begin is not None:
                shown.add(int(begin // STEP_SECONDS) + 1)
        empty = [str(k) for k in range(1, count + 1) if k not in shown]
        if empty:
            problems["motion-empty-step"] = f"nothing changes in step {', '.join(empty)}"
        issues = [Issue(code=code, message=message) for code, message in problems.items()]
        return cls(steps=count, problems=issues)

    def issues(self, planned: int) -> list[Issue]:
        """The problems of a slide whose storyboard has ``planned`` steps."""
        if self.steps == planned:
            return self.problems
        wanted = (
            f'the section must have data-steps="{planned}"'
            if planned
            else "this slide has no storyboard: draw it static, with no animation"
        )
        others = [i for i in self.problems if i.code != "motion-steps"]
        return [Issue(code="motion-steps", message=wanted), *others]

    @classmethod
    def _animation_problems(cls, tag: str, attrs: dict[str, str], steps: int) -> dict[str, str]:
        found: dict[str, str] = {}
        if attrs.get("attributename") in _COLORS or any(
            "var(" in attrs.get(name, "") for name in ("values", "from", "to", "by")
        ):
            found["motion-color"] = (
                "a browser ignores var() in an animation: never animate a color; draw a second "
                "shape on top and animate its opacity"
            )
        if "repeatcount" in attrs or "repeatdur" in attrs:
            found["motion-loop"] = "an animation plays once: remove repeatCount and repeatDur"
        if tag != "animatemotion" and not attrs.get("attributename"):
            found["motion-target"] = f"<{tag}> needs attributeName"
        if attrs.get("fill") != "freeze":
            found["motion-freeze"] = 'every animation element needs fill="freeze"'
        begin = cls._seconds(attrs.get("begin", "0"))
        duration = cls._seconds(attrs.get("dur", "0"))
        if (
            begin is None
            or duration is None
            or not 0 <= begin < steps * STEP_SECONDS
            or (tag != "set" and duration <= 0)
            or begin + duration > (begin // STEP_SECONDS + 1) * STEP_SECONDS
        ):
            found["motion-time"] = (
                f"begin and dur must be times, and each animation starts and ends inside one step "
                f"of {STEP_SECONDS}s, up to {steps * STEP_SECONDS}s"
            )
        return found

    @classmethod
    def _steps(cls, value: str | None) -> int | None:
        """The steps that ``data-steps`` names: 0 without it, None when it is not allowed."""
        if value is None:
            return 0
        number = cls._seconds(value)
        allowed = number is not None and not number % 1 and 2 <= number <= MOTION_STEPS.value
        return int(number) if allowed else None

    @staticmethod
    def _moves_by_css(style: str) -> bool:
        declarations = (part.partition(":") for part in style.split(";"))
        return any(
            name.strip().lower().startswith(("animation", "transition"))
            and value.strip().lower() != "none"
            for name, _, value in declarations
        )

    @staticmethod
    def _seconds(value: str) -> float | None:
        """A finite time such as ``3``, ``3s`` or ``200ms``."""
        text = value.strip()
        scale = 0.001 if text.endswith("ms") else 1
        try:
            number = float(text.removesuffix("ms").removesuffix("s")) * scale
        except ValueError:
            return None
        return number if math.isfinite(number) else None
