import asyncio
from collections.abc import Mapping

from decks.models.theme import ThemeName
from decks.prompting.services import PromptTemplates
from decks.slides.canvas import STEP_SECONDS
from decks.slides.chrome import Chrome
from decks.slides.models import SlideHtml
from decks.slides.motion import SlideMotion
from decks.slides.pages import TEMPLATES, DeckPages


class SlideRenderer:
    """Render one slide to a 1280 x 720 PNG with headless Chrome."""

    def __init__(self, chrome: Chrome, pages: DeckPages) -> None:
        self._chrome = chrome
        self._pages = pages
        self._shot = pages.asset("shot.js")
        self._templates = PromptTemplates(TEMPLATES)

    async def png(
        self,
        slide: SlideHtml,
        theme: ThemeName,
        *,
        images: Mapping[str, str] | None = None,
        step: int | None = None,
    ) -> bytes:
        """The picture of ``slide`` at the end of ``step``. None: the last step."""
        seek = self._templates.render("seek.js.j2", step=step, step_seconds=STEP_SECONDS)
        script = self._shot + seek
        page = self._pages.render([slide], theme, title="shot", script=script, images=images)
        return await self._chrome.screenshot(page)

    async def pngs(
        self, slide: SlideHtml, theme: ThemeName, *, images: Mapping[str, str] | None = None
    ) -> list[bytes]:
        """One picture for each step of ``slide``, or one picture of a static slide."""
        steps = SlideMotion.of(slide).steps
        shots = range(1, steps + 1) if steps else [None]
        return await asyncio.gather(
            *(self.png(slide, theme, images=images, step=step) for step in shots)
        )
