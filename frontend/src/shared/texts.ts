export const SHARED_TEXTS = {
  loading: "Loading",
  retry: "Retry",
  cancel: "Cancel",
  session: {
    title: "Your session ended",
    body: "Sign in again to continue. Saved slides stay.",
    signIn: "Sign in again",
  },
  error: {
    title: "Something went wrong",
    unknown: "The request failed. Try again in a few minutes.",
    network: "Cannot reach the server. Check your connection and try again.",
    byCode: {
      NotAuthenticatedError: "Your session ended. Sign in again.",
      ProjectNotFoundError: "This deck no longer exists.",
      TokenBudgetExceededError: "This deck used its token budget. Raise the budget to continue.",
      TurnInProgressError: "The assistant is still working on your last message.",
      PlanLockedError: "The plan is already approved. Ask for changes in the chat.",
      PlanMissingError: "There is no plan to approve yet.",
      PlanIncompleteError: "The plan is not complete. Answer the remaining questions first.",
      ToolCallNotFoundError: "This value is no longer available.",
      ToolFieldNotFoundError: "This value is no longer available.",
      UploadTooLargeError: "The file is too large. Use a picture of 10 MB or less.",
      UnsupportedMediaError: "This file cannot be used. Choose a PNG, JPEG or WebP picture.",
      UploadLimitError: "This deck has the maximum number of pictures.",
    } as Readonly<Record<string, string>>,
  },
} as const;
