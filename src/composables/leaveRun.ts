import { nextTick } from "vue";
import { isNavigationFailure, NavigationFailureType, type Router } from "vue-router";
import { dispatchCommand } from "@/sim/commandBus.js";
import { GameState } from "@/sim/GameRunState.js";
import { useGameStore } from "@/stores/game.js";

type EndScreenPath = "/game-over" | "/victory";

// Leaves the game screen for good. Browser Back cancels a navigation under way, also after
// the router has stopped the worker, and the board left on screen would have no simulation.
// So a cancelled one starts again. One caller does it: two would go on cancelling each other.
export async function leaveGame(router: Router, path: "/" | EndScreenPath, run: "keep" | "end" = "end"): Promise<void> {
  const gameStore = useGameStore();
  if (gameStore.leavingRun) return;
  // Cross-module: the game screen then asks nothing on Back, and the router tells the worker
  // whether the run is over. Ending it would delete the stored checkpoint.
  gameStore.leavingRun = run;
  try {
    let failure = await router.push(path);
    while (isNavigationFailure(failure, NavigationFailureType.cancelled) && isOnGameScreen(router)) {
      failure = await router.push(path);
    }
  } finally {
    gameStore.leavingRun = null;
  }
}

function isOnGameScreen(router: Router): boolean {
  return router.currentRoute.value.path === "/game";
}

export async function endRun(router: Router): Promise<void> {
  // Finalizes gems, history, and the end screen in the worker. Its dispose does the same for
  // a run still going, if this command comes too late.
  dispatchCommand({ commandId: 0, type: "action:endRun" });
  await leaveGame(router, "/game-over");
}

// Leaves a run that Continue on the main menu resumes from its last cleared wave.
export async function saveAndQuit(router: Router): Promise<void> {
  const gameStore = useGameStore();
  await leaveGame(router, "/", "keep");
  if (isOnGameScreen(router)) return;
  // The last tick before the pause may have ended the run, and then there is nothing to keep.
  if (gameStore.state === GameState.GAME_OVER || gameStore.state === GameState.VICTORY) {
    await router.push(gameStore.state === GameState.VICTORY ? "/victory" : "/game-over");
    return;
  }
  // The game screen has to be gone before its map is. A map left here would let the
  // browser's Forward and Back buttons start a new run on it.
  await nextTick();
  gameStore.resetToMenu();
}
