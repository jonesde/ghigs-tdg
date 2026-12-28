import type { EndScreenPayload } from "@/sim/GameRunState.js";
import type { ConfirmPayload, HostBindings, PersistStateSlice, SoundName, UiEvent } from "@/sim/HostBindings.js";
import { stampRunHistoryDate } from "@/sim/PersistState.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import type { SoundManager } from "@/sound/SoundManager.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { recordBankedRewards, storeRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { useUiStore } from "@/stores/ui.js";

export class MainThreadHostBindings implements HostBindings {
  private sound: SoundManager;
  // Whether the one stored checkpoint is this run's: it was resumed, or a wave clear stored it.
  private ownsStoredCheckpoint: boolean;
  private lastSaveRefused = false;

  // One instance serves one run, and is made before the run takes the checkpoint to resume.
  constructor(sound: SoundManager) {
    this.sound = sound;
    this.ownsStoredCheckpoint = useGameStore().pendingCheckpoint !== null;
  }

  playSound(name: SoundName): void {
    this.sound.play(name);
  }

  notifyUi(event: UiEvent): void {
    const uiStore = useUiStore();
    switch (event.type) {
      case "showNotification":
        uiStore.showNotification(event.message);
        break;
      case "endGame": {
        const gameStore = useGameStore();
        const { victory, ...data } = event.payload;
        gameStore.triggerEnd(victory, data as Omit<EndScreenPayload, "victory">);
        break;
      }
    }
  }

  syncGridTower(_x: number, _y: number, _placed: boolean): void {}

  saveCheckpoint(checkpoint: RunCheckpoint | null): void {
    if (checkpoint) {
      // It counts the run's rewards as paid. After a refused save the stored one stays, and
      // resuming from there pays what the save never got.
      if (this.lastSaveRefused) return;
      if (storeRunCheckpoint(checkpoint)) this.ownsStoredCheckpoint = true;
      return;
    }
    if (this.ownsStoredCheckpoint) storeRunCheckpoint(null);
    this.ownsStoredCheckpoint = false;
  }

  schedulePersistSave(state: PersistStateSlice): void {
    const persistStore = usePersistStore();
    // Field-by-field assignment to preserve Pinia reactivity on each field.
    // Object.assign on $state can break reactivity in some Pinia versions.
    persistStore.gems = state.gems;
    // buildPersistSlice already deep-cloned every bucket, so the whole record
    // can be replaced without aliasing the worker's live state.
    persistStore.themeProgress = state.themeProgress;
    persistStore.activeWaves = { ...state.activeWaves };
    // Host-side wall-clock stamp: the worker stores workerRunDateSentinel so
    // replays stay deterministic; the real date is applied here on receipt.
    for (const entry of state.runHistory) {
      stampRunHistoryDate(entry, Date.now());
    }
    // unlocked + generalAddons are main-thread-owned (skill tree) and are NOT
    // overwritten here — the worker never mutates them and would otherwise
    // clobber mid-run unlocks/addon changes with its stale init-time copy.
    persistStore.runHistory = [...state.runHistory];
    this.lastSaveRefused = !persistStore.save();
    if (!this.lastSaveRefused && this.ownsStoredCheckpoint) recordBankedRewards(state.bankedRewards);
  }

  requestConfirm(payload: ConfirmPayload): Promise<boolean> {
    const uiStore = useUiStore();
    const themeStore = useMapThemeStore();
    const visual = themeStore.getDefaultTowerVisual(payload.towerType);
    const towerName = visual?.name ?? payload.towerType;
    return new Promise<boolean>((resolve) => {
      uiStore.showConfirm({
        title: payload.isRefund ? "Full Refund" : "Sell Tower",
        message: `${payload.isRefund ? "Refund" : "Sell"} ${towerName} (Lv ${payload.towerLevel}) for ${payload.sellValue}g?`,
        confirmLabel: payload.isRefund ? "Refund" : "Sell",
        cancelLabel: "Keep",
        onConfirm: () => resolve(true),
        onCancel: () => resolve(false),
      });
    });
  }
}
