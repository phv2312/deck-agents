from typing import Self

from decks.agents.context import ProjectContext
from decks.agents.exceptions import (
    PlanIncompleteError,
    PlanMetaMissingError,
    UnbackedNumbersError,
)
from decks.models.plan import Plan, PlannedSlideInput, PlannedSlidePatch
from decks.models.theme import ThemeName
from decks.repos import PlanRepository, ResearchRepository
from decks.repos.exceptions import SlideNotFoundError


class InterviewService:
    def __init__(self, plan: PlanRepository, research: ResearchRepository) -> None:
        self._plan = plan
        self._research = research

    @classmethod
    def from_context(cls, ctx: ProjectContext) -> Self:
        return cls(ctx.repos.plan, ctx.repos.research)

    async def require_backed(self, slides: list[PlannedSlideInput]) -> None:
        """Check the numbers that an agent puts on slides. The user can write any number."""
        notes = await self._research.find()
        if notes is None:
            return
        self._reject({slide.title: notes.unbacked_numbers(slide) for slide in slides})

    async def require_backed_patch(self, slide_id: str, patch: PlannedSlidePatch) -> None:
        """Check only the numbers that the change adds: the slide can hold ones of the user."""
        notes = await self._research.find()
        slide = (await self._plan.get()).slide(slide_id)
        if notes is None or slide is None:
            return  # a change of an unknown slide reports it itself
        changed = slide.patched(patch)
        before = set(notes.unbacked_numbers(slide.as_input()))
        added = [n for n in notes.unbacked_numbers(changed.as_input()) if n not in before]
        self._reject({changed.title: added})

    def _reject(self, unbacked: dict[str, list[str]]) -> None:
        listed = "; ".join(f"'{title}': {', '.join(n)}" for title, n in unbacked.items() if n)
        if listed:
            raise UnbackedNumbersError(listed)

    async def set_meta(self, *, audience: str | None, theme: ThemeName | None) -> Plan:
        given = {"audience": audience, "theme": theme}
        plan = await self._plan.get()
        changed = plan.model_copy(update={k: v for k, v in given.items() if v})
        return await self._plan.commit(changed)

    async def add_slides(
        self, slides: list[PlannedSlideInput], *, after_id: str | None, added: bool = False
    ) -> tuple[list[str], Plan]:
        """Add ``slides`` and return their ids with the saved plan."""
        self._require_meta(await self._plan.get())
        return await self._plan.add_slides(slides, after_id=after_id, added=added)

    async def move_slide(self, slide_id: str, after_id: str | None) -> Plan:
        return await self._plan.move_slide(slide_id, after_id)

    async def update_slide(self, slide_id: str, patch: PlannedSlidePatch) -> Plan:
        return await self._plan.update_slide(slide_id, patch)

    async def set_motion(self, slide_id: str, steps: list[str]) -> Plan:
        """Change only the animation steps of a slide. No steps make it static."""
        slide = (await self._plan.get()).slide(slide_id)
        if slide is None:
            raise SlideNotFoundError(slide_id)
        content = slide.content.model_copy(update={"motion": steps})
        patch = PlannedSlidePatch(content=content)
        await self.require_backed_patch(slide_id, patch)
        return await self._plan.update_slide(slide_id, patch)

    async def remove_slide(self, slide_id: str) -> Plan:
        return await self._plan.remove_slide(slide_id)

    async def approve(self) -> Plan:
        plan = await self._plan.get()
        if plan.missing:
            raise PlanIncompleteError(plan.missing)
        approved = plan.model_copy(update={"approved": True})
        await self._plan.save(approved)
        return approved

    def _require_meta(self, plan: Plan) -> None:
        gaps = plan.meta_gaps
        if gaps:
            raise PlanMetaMissingError(gaps)
