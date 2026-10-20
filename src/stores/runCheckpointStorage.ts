import { isRunCheckpoint, type RunCheckpoint } from "@/sim/runCheckpoint.js";

// The one saved run, kept apart from the persist save so a corrupt or outdated
// checkpoint can be dropped without touching progress. Every access is guarded:
// storage can be blocked, full, or cleared under us.
const storageKey = "ghigs_checkpoint_1";

export function loadRunCheckpoint(): RunCheckpoint | null {
  try {
    const raw = localStorage.getItem(storageKey);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    return isRunCheckpoint(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

export function storeRunCheckpoint(checkpoint: RunCheckpoint | null): void {
  try {
    if (checkpoint) localStorage.setItem(storageKey, JSON.stringify(checkpoint));
    else localStorage.removeItem(storageKey);
  } catch {
    // Storage blocked or full: the run simply cannot be resumed later.
  }
}
