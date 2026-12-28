export const PAGE_TEXTS = {
  backToDecks: "All decks",
  unknownProject: "Deck not found",
  openChat: "Open chat",
  collapseChat: "Collapse chat",
  rightPane: "Workspace",
  buildDeckMessage: "The plan is approved. Build the deck.",
  deck: {
    approved: { title: "Plan approved", hint: "The assistant builds the deck next. Follow along in the chat." },
    generating: { title: "Building the deck" },
    generated: { title: "Your deck is ready", hint: "The slide editor comes in the next step.", slides: (count: number): string => `Built ${count} ${count === 1 ? "slide" : "slides"}.` },
    working: "Starting the build",
  },
} as const;
