import Box from "@mui/material/Box";

import { INTERVIEW_TEXTS } from "@/features/interview/texts";

const BULLET_ROWS = [64, 80, 96];
const CHART_BARS = [
  { x: 90, height: 24 },
  { x: 106, height: 40 },
  { x: 122, height: 32 },
];
const CHART_BASE = 102;
const STEP_SECONDS = 0.2;
const LOOP = { transformBox: "fill-box", animationDuration: "3.6s", animationIterationCount: "infinite", animationTimingFunction: "ease-in-out" } as const;

/** A slide builds itself on a loop: the title, then the bullets, then the chart. The card floats over a second one. */
const SLIDE_SX = {
  width: "14rem",
  height: "14rem",
  color: "text.primary",
  "& .face": { fill: (theme: { palette: { background: { paper: string } } }) => theme.palette.background.paper },
  "& .accent": { fill: (theme: { palette: { primary: { main: string } } }) => theme.palette.primary.main },
  "& .card": { animation: "slide-float 3.6s ease-in-out infinite" },
  "& .line": { ...LOOP, transformOrigin: "left", animationName: "slide-write" },
  "& .bar": { ...LOOP, transformOrigin: "bottom", animationName: "slide-grow" },
  "@keyframes slide-float": { "0%, 100%": { transform: "translateY(0)" }, "50%": { transform: "translateY(-6px)" } },
  "@keyframes slide-write": { "0%": { transform: "scaleX(0)", opacity: 0 }, "20%, 85%": { transform: "scaleX(1)", opacity: 1 }, "100%": { transform: "scaleX(1)", opacity: 0 } },
  "@keyframes slide-grow": { "0%": { transform: "scaleY(0)", opacity: 0 }, "25%, 80%": { transform: "scaleY(1)", opacity: 1 }, "95%, 100%": { transform: "scaleY(1)", opacity: 0 } },
  "@media (prefers-reduced-motion: reduce)": { "& *": { animation: "none" } },
};

function delay(step: number): React.CSSProperties {
  // Backwards fill keeps a part hidden until its turn comes.
  return { animationDelay: `${step * STEP_SECONDS}s`, animationFillMode: "backwards" };
}

/** Shown while the assistant works and there is no question or plan to show yet. The chat already says it in words. */
export function WorkingNotice(): React.JSX.Element {
  return (
    <div role="status" className="flex min-h-full items-center justify-center">
      <Box component="svg" viewBox="0 0 160 160" role="img" aria-label={INTERVIEW_TEXTS.working.title} sx={SLIDE_SX}>
        <rect x="28" y="28" width="120" height="84" rx="10" fill="none" stroke="currentColor" strokeWidth="3" opacity="0.25" />
        <g className="card">
          <rect className="face" x="12" y="42" width="128" height="76" rx="10" stroke="currentColor" strokeWidth="4" />
          <rect className="line accent" x="24" y="52" width="60" height="7" rx="3.5" style={delay(0)} />
          {BULLET_ROWS.map((y, index) => (
            <rect key={y} className="line" x="24" y={y + 6} width="56" height="5" rx="2.5" fill="currentColor" style={delay(index + 1)} />
          ))}
          {CHART_BARS.map((bar, index) => (
            <rect key={bar.x} className="bar accent" x={bar.x} y={CHART_BASE - bar.height} width="10" height={bar.height} rx="2" style={delay(index + 4)} />
          ))}
        </g>
      </Box>
    </div>
  );
}
