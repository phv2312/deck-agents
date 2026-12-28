import type { UsageTier } from "@/features/usage/types";

/** User-facing text of the usage feature. Each string lives here. */
export const USAGE_TEXTS = {
  open: (percent: number): string => `Token usage: ${percent}% of the budget used`,
  heading: "of token budget used",
  remaining: (left: string): string => `${left} left`,
  exhausted: "Budget used up",
  usedOfBudget: (percent: number, budget: string): string => `tokens left. ${percent}% of ${budget} used`,
  tier: {
    cheap: "Low",
    moderate: "Moderate",
    near: "Almost used up",
    limit: "Out of budget",
  } satisfies Record<UsageTier, string>,
  hint: {
    cheap: "Plenty of budget left. Replies are still cheap.",
    moderate: "About half of the budget is used. Plan your next requests.",
    near: "The budget is almost used up. Raise it to keep working.",
    limit: "The budget is used up. Raise it to send messages or edit with AI.",
  } satisfies Record<UsageTier, string>,
  used: (used: string, budget: string): string => `${used} of ${budget} tokens used`,
  left: (left: string): string => `${left} tokens left`,
  input: "Input",
  output: "Output",
  cached: (cached: string, share: number): string => `${cached} cached (${share}% of input)`,
  budget: { label: "Token budget", save: "Save budget", saving: "Saving the budget", invalid: "Enter a whole number from 1 to 1,000,000,000." },
  loadFailed: "Token usage could not be loaded.",
  blocked: "This deck used its token budget. Raise the budget in the usage panel to continue.",
} as const;
