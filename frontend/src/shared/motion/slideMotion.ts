/** One step of an animated slide, in seconds. The server writes the slides with the same number. */
export const STEP_SECONDS = 3;
/** Stop just before the end of a step: what begins there belongs to the next one. */
const EDGE_SECONDS = 0.05;
const STYLE_ID = "slide-motion";

/** How many steps the slide of this page has. Zero for a static slide. */
export function stepsOf(doc: Document): number {
  return Number(doc.querySelector("section.slide")?.getAttribute("data-steps") ?? 0) || 0;
}

export function endOf(step: number): number {
  return Math.max(0, step * STEP_SECONDS - EDGE_SECONDS);
}

export function drawingsOf(doc: Document): SVGSVGElement[] {
  return Array.from(doc.querySelectorAll<SVGSVGElement>("section.slide svg"));
}

/** Hide the texts of the later steps. The rule is outside the section, so it is never saved. */
export function revealStep(doc: Document, step: number): void {
  let style = doc.getElementById(STYLE_ID);
  if (!style) {
    style = doc.createElement("style");
    style.id = STYLE_ID;
    doc.head.append(style);
  }
  const later = Array.from({ length: stepsOf(doc) - step }, (_, at) => `[data-step="${step + at + 1}"]`);
  style.textContent = later.length > 0 ? `${later.join(",")}{visibility:hidden}` : "";
}

/** Stand still at the end of `step`. Without a step, at the last one. A static slide does not change. */
export function showStep(doc: Document, step: number = stepsOf(doc)): void {
  if (stepsOf(doc) === 0) return;
  for (const drawing of drawingsOf(doc)) {
    drawing.pauseAnimations();
    drawing.setCurrentTime(endOf(step));
  }
  revealStep(doc, step);
}
