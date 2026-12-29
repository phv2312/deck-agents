// A store outside React, because the API client sets it and it has no component.
let expired = false;
const listeners = new Set<() => void>();

export function expireSession(): void {
  expired = true;
  for (const listener of listeners) listener();
}

export function isSessionExpired(): boolean {
  return expired;
}

export function subscribeSession(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
