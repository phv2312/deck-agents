import type { Phase } from "@/features/projects/types";

/** User-facing text of the projects feature. Each string lives here. */
export const PROJECT_TEXTS = {
  title: "Your decks",
  count: (total: number): string => `${total} ${total === 1 ? "deck" : "decks"}`,
  newDeck: "New deck",
  empty: { title: "No decks yet", hint: "Create a deck and the assistant asks for what it needs." },
  untitled: "Untitled deck",
  creating: "Creating the deck",
  delete: {
    action: (name: string): string => `Delete deck ${name}`,
    confirm: "Delete deck",
    title: "Delete this deck?",
    body: (name: string): string => `The deck "${name}" and its chat will be deleted. You cannot undo this.`,
    submitting: "Deleting the deck",
  },
  slides: (count: number): string => `${count} ${count === 1 ? "slide" : "slides"}`,
  noSlides: "No slides yet",
  thumbnailTitle: (name: string): string => `First slide of ${name}`,
  noThumbnail: "No preview yet",
  working: "The assistant is working",
  phase: {
    draft: "Draft",
    interviewing: "Needs your answer",
    review: "Plan to review",
    approved: "Plan approved",
    generating: "Building",
    generated: "Ready",
  } satisfies Record<Phase, string>,
} as const;
