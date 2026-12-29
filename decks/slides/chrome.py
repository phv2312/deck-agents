import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Page, ViewportSize, async_playwright

from decks import limits
from decks.slides.canvas import CANVAS_H, CANVAS_W
from decks.slides.exceptions import ChromeFailedError


class Chrome:
    """Headless Chrome, through Playwright: load a page, then read it or take a picture of it.

    Each call starts its own browser and closes it.
    """

    MEASURE_VIEWPORT = ViewportSize(width=1400, height=900)
    SLIDE_VIEWPORT = ViewportSize(width=CANVAS_W, height=CANVAS_H)
    # The page holds HTML that a model wrote: no host resolves, so it reaches no network.
    FLAGS = (
        "--host-resolver-rules=MAP * ~NOTFOUND",
        "--webrtc-ip-handling-policy=disable_non_proxied_udp",  # WebRTC needs no host name
    )

    def __init__(
        self,
        *,
        timeout: float = limits.CHROME_SECONDS.value,
        concurrency: int = limits.CHROME_PROCESSES.value,
    ) -> None:
        self._timeout = timeout
        self._gate = asyncio.Semaphore(concurrency)

    async def measurement(self, html: str) -> str:
        """The text that the measuring script of the page ``html`` writes into it."""
        async with self._page(html, self.MEASURE_VIEWPORT) as page:
            # The script adds it at the end of the body. A slide cannot put an element there.
            return await page.locator("body > pre#measure").last.text_content() or ""

    async def screenshot(self, html: str) -> bytes:
        """A PNG of the top-left 1280 x 720 of the page ``html``."""
        async with self._page(html, self.SLIDE_VIEWPORT) as page:
            return await page.screenshot()

    @asynccontextmanager
    async def _page(self, html: str, viewport: ViewportSize) -> AsyncGenerator[Page]:
        try:
            async with self._gate, asyncio.timeout(self._timeout), async_playwright() as playwright:
                # Playwright starts Chrome without its sandbox unless it is asked for.
                browser = await playwright.chromium.launch(chromium_sandbox=True, args=self.FLAGS)
                page = await browser.new_page(viewport=viewport)
                await page.set_content(html)
                yield page
        except TimeoutError as error:
            raise ChromeFailedError(detail=f"timeout after {self._timeout:g}s") from error
        except PlaywrightError as error:
            raise ChromeFailedError(detail=error.message[:500]) from error
