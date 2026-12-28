import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { legalSites, progressiveConfigFromMap, replayProgressiveBoard } from "@/sim/grid/ProgressiveMap.js";
import { createDefaultPersistState } from "@/sim/PersistState.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { createTestThemeBundle, MockHostBindings } from "./mock-stores";

const firstProgressiveMapIndex = 36;
const firstHoldWave = 3;

function buildFirstTower(engine: GameEngine): void {
  const grid = engine.grid!;
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      if (!grid.isTerrain(tileX, tileY) || !grid.canBuild(tileX, tileY)) continue;
      if (engine.towerManager!.build("basic", tileX, tileY, engine.persistState, grid, 10)) return;
    }
  }
}

function clearWave(engine: GameEngine, wave: number): void {
  engine.runState.state = GameState.PLAYING;
  while (engine.waveManager!.currentWave < wave) engine.waveManager!.startNextWave();
  engine.waveManager!.queue.length = 0;
  engine.enemyManager!.clear();
  engine.update(1 / 60);
}

function storedForm(checkpoint: RunCheckpoint | null): RunCheckpoint {
  if (!checkpoint) throw new Error("The engine has no checkpoint to capture");
  return JSON.parse(JSON.stringify(checkpoint)) as RunCheckpoint;
}

// Checkpoints captured from a running engine, in the JSON form localStorage holds.
export function campaignCheckpoint(): RunCheckpoint {
  const engine = new GameEngine(createDefaultPersistState(), createTestThemeBundle(), new MockHostBindings(), 0);
  engine.loadMap(0);
  buildFirstTower(engine);
  clearWave(engine, 2);
  return storedForm(engine.captureCheckpoint());
}

export function progressiveCheckpoint(): RunCheckpoint {
  const engine = new GameEngine(createDefaultPersistState(), createTestThemeBundle(), new MockHostBindings(), 0);
  engine.loadMap(firstProgressiveMapIndex);
  clearWave(engine, firstHoldWave);
  const board = replayProgressiveBoard(progressiveConfigFromMap(engine.runState.map)!, engine.progressivePlacements);
  const templateIndex = engine.progressiveOffer[0]!;
  const site = legalSites(board.board, board.catalog, templateIndex)[0]!;
  engine.placeProgressiveBlock(templateIndex, site.rotation, site.blockX, site.blockY);
  return storedForm(engine.captureCheckpoint());
}
