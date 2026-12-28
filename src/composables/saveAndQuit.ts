import { nextTick } from "vue";
import type { Router } from "vue-router";
import { useGameStore } from "@/stores/game.js";

// Leaves a run that Continue on the main menu resumes from its last cleared wave.
export async function saveAndQuit(router: Router): Promise<void> {
  const gameStore = useGameStore();
  // Cross-module: the leave guard of GameScreen then asks nothing, and the router tells the
  // worker to stop without ending the run, which would delete the stored checkpoint.
  gameStore.keepRunOnLeave = true;
  await router.push("/");
  if (router.currentRoute.value.path !== "/") return;
  // The game screen has to be gone before its map is. A map left here would let the
  // browser's Forward and Back buttons start a new run on it.
  await nextTick();
  gameStore.resetToMenu();
}
