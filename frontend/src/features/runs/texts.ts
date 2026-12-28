/** User-facing text of the runs feature. Each string lives here. */
export const RUN_TEXTS = {
  cancel: "Stop building",
  writing: (count: number): string => `Writing ${count} ${count === 1 ? "slide" : "slides"}. You can still edit the others.`,
  cancelFailed: "Could not stop. Try again.",
} as const;
