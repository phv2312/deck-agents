import { useEffect, useRef, useState } from "react";

import { STEP_SECONDS, drawingsOf, endOf, revealStep, showStep, stepsOf } from "@/shared/motion";

export interface SlideMotion {
  /** Zero for a static slide. */
  steps: number;
  /** The step that the page shows, from 0: before the first one. */
  step: number;
  next: () => void;
  previous: () => void;
  /** Play every step from the start. */
  play: () => void;
  /** Show the last step, where the slide is complete and can be edited. */
  rest: () => void;
}

/** The steps of the open slide. The page runs no script, so the parent moves its time. */
export function useSlideMotion(doc: Document | null): SlideMotion {
  const [shown, setShown] = useState<{ doc: Document; step: number } | null>(null);
  const timer = useRef(0);
  const steps = doc ? stepsOf(doc) : 0;
  const step = shown && shown.doc === doc ? shown.step : steps;
  // A running play belongs to one page: it stops with it.
  useEffect(() => () => cancelAnimationFrame(timer.current), [doc]);

  const show = (target: number): void => {
    cancelAnimationFrame(timer.current);
    if (!doc || stepsOf(doc) === 0) return;
    showStep(doc, target);
    setShown({ doc, step: target });
  };

  const run = (from: number, to: number): void => {
    show(from);
    const drawings = doc ? drawingsOf(doc) : [];
    const [clock] = drawings;
    if (!doc || !clock || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      show(to);
      return;
    }
    for (const drawing of drawings) drawing.unpauseAnimations();
    let last = from;
    const tick = (): void => {
      const time = clock.getCurrentTime();
      if (time >= endOf(to)) {
        show(to);
        return;
      }
      const now = Math.min(to, Math.floor(time / STEP_SECONDS) + 1);
      // Only a new step renders the editor again, not each frame.
      if (now !== last) {
        last = now;
        revealStep(doc, now);
        setShown({ doc, step: now });
      }
      timer.current = requestAnimationFrame(tick);
    };
    timer.current = requestAnimationFrame(tick);
  };

  return {
    steps,
    step,
    next: () => (step < steps ? run(step, step + 1) : undefined),
    previous: () => (step > 0 ? show(step - 1) : undefined),
    play: () => run(0, steps),
    // The slide may have changed, so its steps are read again.
    rest: () => show(doc ? stepsOf(doc) : 0),
  };
}
