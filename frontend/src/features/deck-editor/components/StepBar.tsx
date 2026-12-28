import NavigateBefore from "@mui/icons-material/NavigateBefore";
import NavigateNext from "@mui/icons-material/NavigateNext";
import PlayArrow from "@mui/icons-material/PlayArrow";
import IconButton from "@mui/material/IconButton";
import Typography from "@mui/material/Typography";

import type { SlideMotion } from "@/features/deck-editor/hooks/useSlideMotion";
import { EDITOR_TEXTS } from "@/features/deck-editor/texts";

const M = EDITOR_TEXTS.motion;

/** The controls of an animated slide. */
export function StepBar({ motion }: { motion: SlideMotion }): React.JSX.Element {
  return (
    <div role="group" aria-label={M.label} className="flex items-center justify-center gap-1">
      <IconButton aria-label={M.previous} title={M.previous} disabled={motion.step === 0} onClick={motion.previous}>
        <NavigateBefore />
      </IconButton>
      <IconButton aria-label={M.play} title={M.play} onClick={motion.play}><PlayArrow /></IconButton>
      <IconButton aria-label={M.next} title={M.next} disabled={motion.step === motion.steps} onClick={motion.next}>
        <NavigateNext />
      </IconButton>
      <Typography variant="caption" color="text.secondary" role="status">{M.status(motion.step, motion.steps)}</Typography>
    </div>
  );
}
