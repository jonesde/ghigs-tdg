import type { SimThemeBundle } from "@/render/themes/simThemeBundle.js";
import type { Command } from "./Command.js";
import type { ConfirmPayload, PersistStateSlice, SoundName, UiEvent } from "./HostBindings.js";
import type { PersistState } from "./PersistState.js";
import type { WorkerPerfSample } from "./perfTrace.js";
import type { RunCheckpoint } from "./runCheckpoint.js";
import type { SimulationSnapshot } from "./SimulationSnapshot.js";

// Worker → Main
export type WorkerToMainMessage =
  | { type: "snapshot"; snapshot: SimulationSnapshot }
  | { type: "playSound"; name: SoundName }
  | { type: "notifyUi"; event: UiEvent }
  | { type: "schedulePersistSave"; state: PersistStateSlice }
  | { type: "gridTowerSync"; x: number; y: number; placed: boolean }
  | { type: "checkpoint"; checkpoint: RunCheckpoint | null }
  | { type: "requestConfirm"; payload: ConfirmPayload; requestId: number }
  | { type: "workerReady" }
  // The run has no simulation. workerError reports what the worker survives.
  | { type: "initFailed"; message: string; stack?: string }
  | { type: "disposed" }
  | { type: "workerError"; message: string; stack?: string }
  // Once a second, and only when the init message set perf. Carries the last
  // tick's phase times plus the window counters. Absent from normal play.
  | { type: "perfSample"; sample: WorkerPerfSample };

// Main → Worker
export type MainToWorkerMessage =
  | {
      type: "init";
      persistState: PersistState;
      themeBundle: SimThemeBundle;
      mapIndex: number;
      // A new one for every run (GameEngine.runSeed). A checkpoint brings its own, which wins.
      runSeed: number;
      randomMapParams?: unknown;
      progressiveMapParams?: unknown;
      // A wave-boundary save to replay onto the loaded map instead of starting at wave 0.
      checkpoint?: RunCheckpoint;
      // Main thread sets this only for a dev build opened with ?perf=1.
      perf?: boolean;
    }
  | { type: "command"; command: Command }
  | { type: "confirmResult"; requestId: number; confirmed: boolean }
  // keepRun leaves the run unfinished, so its stored checkpoint can be resumed. Without it a
  // run still going is ended, with its end-of-run gems and history entry.
  | { type: "dispose"; keepRun?: boolean }
  // Main thread consumed the snapshot with this frameId; the worker may post the
  // next one. Stale acks (frameId < lastPostedFrameId, e.g. a duplicate render or
  // an ack from before an init) are ignored.
  | { type: "snapshotAck"; frameId: number };
