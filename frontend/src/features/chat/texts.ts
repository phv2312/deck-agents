import type { ToolStatus } from "@/features/chat/types";

interface ToolCounts {
  running: number;
  failed: number;
}

/** User-facing text of the chat feature. Each string lives here. */
export const CHAT_TEXTS = {
  panelLabel: "Chat",
  composer: {
    label: "Message",
    placeholder: "Describe the deck you want, or ask for a change",
    send: "Send message",
    hint: "Enter to send. Shift + Enter for a new line.",
  },
  pictures: {
    attach: "Attach a picture",
    uploading: "Uploading the picture",
    listLabel: "Pictures of this deck",
    mentionLabel: "Pictures to mention",
    mention: (id: string, name: string): string => `Mention ${name} with @${id}`,
  },
  empty: {
    title: "What is this deck for?",
    body: "Tell the assistant the topic and the audience. Type @ to use a picture you attached.",
  },
  assistantWorking: "The assistant is working",
  unavailable: "This chat cannot be opened. Go back to All decks and open a deck that exists.",
  turnFailed: "Your last message was not sent. Send it again.",
  tools: {
    used: (count: number): string => `Used ${count} ${count === 1 ? "tool" : "tools"}`,
    using: "Using tools",
    summary: ({ running, failed }: ToolCounts): string => {
      const parts = [running > 0 ? `${running} running` : "", failed > 0 ? `${failed} failed` : ""].filter(Boolean);
      return parts.length > 0 ? parts.join(", ") : "Done";
    },
    progress: {
      searching: (query: string): string => `Searching: ${query}`,
      reading: (url: string): string => `Reading: ${url}`,
      step: (task: string): string => task,
    },
    status: { running: "Running", done: "Done", error: "Error" } satisfies Record<ToolStatus, string>,
  },
} as const;
