import { RunCheckpointSchema } from "@/content/schemas/runCheckpoint.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { useGameStore } from "@/stores/game.js";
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
    // The gems in memory are ahead of the stored ones, and this run would be paid into them.
    const unsaved = useGameStore().unsavedBankedRewards;
    return { ...(checkpoint as RunCheckpoint), ...(unsaved && { banked: unsaved }) };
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
    // Whatever is stored now carries its own banked rewards, or is gone.
    useGameStore().unsavedBankedRewards = null;
    return true;
  } catch {
    return false;
  }
}

// Called after each save that storage accepted, so a resumed run knows which of the waves it
// replays have already paid into the save. A write that fails is tried again with the next save.
export function recordBankedRewards(): void {
  const gameStore = useGameStore();
  const banked = gameStore.unsavedBankedRewards;
  if (!banked) return;
  try {
    const raw = localStorage.getItem(checkpointStorageKey);
    if (raw) storeRunCheckpoint({ ...(JSON.parse(raw) as RunCheckpoint), banked });
    else gameStore.unsavedBankedRewards = null;
  } catch {
    // Unreadable: loadRunCheckpoint drops it when the menu next opens.
  }
}
