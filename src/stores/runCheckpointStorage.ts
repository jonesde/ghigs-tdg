import { RunCheckpointSchema } from "@/content/schemas/runCheckpoint.js";
import type { BankedRunRewards, RunCheckpoint } from "@/sim/runCheckpoint.js";
import { useUiStore } from "@/stores/ui.js";

// The one saved run, kept apart from the persist save so a corrupt or outdated
// checkpoint can be dropped without touching progress. Every access is guarded:
// storage can be blocked, full, or cleared under us.
export const checkpointStorageKey = "ghigs_checkpoint_1";

// Null when no run is saved. A run that does not validate is dropped here, with a
// notice, so the menu never offers a Continue that cannot start.
export function loadRunCheckpoint(): RunCheckpoint | null {
  let raw: string | null = null;
  try {
    raw = localStorage.getItem(checkpointStorageKey);
  } catch {
    return null;
  }
  if (!raw) return null;
  try {
    const checkpoint: unknown = JSON.parse(raw);
    RunCheckpointSchema.parse(checkpoint);
    return checkpoint as RunCheckpoint;
  } catch (error) {
    console.warn("The saved run was dropped:", error);
    dropUnusableCheckpoint();
    return null;
  }
}

export function dropUnusableCheckpoint(): void {
  storeRunCheckpoint(null);
  useUiStore().showNotification("The saved run could not be read and was removed.", 8000);
}

// False when storage is blocked or full: whatever was stored before is still there.
export function storeRunCheckpoint(checkpoint: RunCheckpoint | null): boolean {
  try {
    if (checkpoint) localStorage.setItem(checkpointStorageKey, JSON.stringify(checkpoint));
    else localStorage.removeItem(checkpointStorageKey);
    return true;
  } catch {
    return false;
  }
}

// Called with each persist flush, so a resumed run knows which of the waves it replays
// have already paid into the save.
export function recordBankedRewards(banked: BankedRunRewards): void {
  try {
    const raw = localStorage.getItem(checkpointStorageKey);
    if (raw) storeRunCheckpoint({ ...(JSON.parse(raw) as RunCheckpoint), banked });
  } catch {
    // Unreadable: loadRunCheckpoint drops it when the menu next opens.
  }
}
