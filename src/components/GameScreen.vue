<script setup lang="ts">
import { computed, onMounted, onUnmounted, watch } from "vue";
import { onBeforeRouteLeave, useRouter } from "vue-router";
import { modalDialogOpen } from "@/composables/Input.js";
import { saveAndQuit } from "@/composables/saveAndQuit.js";
import { dispatchCommand } from "@/sim/commandBus.js";
import { GameState } from "@/sim/GameRunState.js";
import { useGameStore } from "@/stores/game.js";
import { useUiStore } from "@/stores/ui.js";
import BasePanel from "./BasePanel.vue";
import BonusPicker from "./BonusPicker.vue";
import DebugPanel from "./DebugPanel.vue";
import EnemyChat from "./EnemyChat.vue";
import GameHud from "./GameHud.vue";
import GameShop from "./GameShop.vue";
import HelpDialog from "./HelpDialog.vue";
import MinimapPanel from "./MinimapPanel.vue";
import PauseMenu from "./PauseMenu.vue";
import ProgressivePlacement from "./ProgressivePlacement.vue";
import SkillTree from "./SkillTree.vue";
import StatsPanel from "./StatsPanel.vue";
import SvgGameRoot from "./SvgGameRoot.vue";
import TowerPanel from "./TowerPanel.vue";
import WaveCountdown from "./WaveCountdown.vue";
import WaveGraph from "./WaveGraph.vue";

const router = useRouter();
const gameStore = useGameStore();
const uiStore = useUiStore();

let popstateHandler: ((event: PopStateEvent) => void) | null = null;
let leaveDialogOpen = false;
const gameUrl = location.href;

watch(
  () => gameStore.state,
  (state) => {
    if (state === GameState.GAME_OVER) router.push("/game-over");
    else if (state === GameState.VICTORY) router.push("/victory");
  },
  { immediate: true },
);

// A browser may skip the extra history entry on Back, because no click followed it, and
// go straight to the screen before the run. The end screens are the only regular way out.
onBeforeRouteLeave((to) => {
  if (!gameStore.isInGame || gameStore.keepRunOnLeave) return true;
  if (to.path === "/game-over" || to.path === "/victory") return true;
  askToLeave();
  return false;
});

function onPopState() {
  // The leave guard answers for a press that reached another route.
  if (location.href !== gameUrl) return;
  // Every Back press consumes the extra history entry, so every press restores it.
  history.pushState(history.state, "", gameUrl);
  askToLeave();
}

function askToLeave() {
  if (leaveDialogOpen) return;
  // The next wave clear would move the wave this dialog names, so the run waits for the answer.
  uiStore.beginOverlayPause();
  const { resumeWave } = gameStore;
  const answers = {
    title: "Leave Run",
    cancelLabel: "Stay",
    onCancel() {
      leaveDialogOpen = false;
      uiStore.endOverlayPause();
    },
  };
  if (resumeWave === null) {
    uiStore.showConfirm({
      ...answers,
      message: "No wave is cleared yet, so there is nothing to resume later. Leaving ends the run.",
      confirmLabel: "End Run",
      onConfirm: endRun,
    });
  } else {
    uiStore.showConfirm({
      ...answers,
      message: `Save and Quit keeps the run as it was after the last cleared wave: Continue resumes at wave ${resumeWave}.`,
      confirmLabel: "Save and Quit",
      onConfirm() {
        leaveDialogOpen = false;
        saveAndQuit(router);
      },
      alternative: { label: "End Run", onChoose: endRun },
    });
  }
  leaveDialogOpen = true;
}

function endRun() {
  leaveDialogOpen = false;
  dispatchCommand({ commandId: 0, type: "action:endRun" });
  router.push("/game-over");
}

onMounted(() => {
  history.pushState(history.state, "", gameUrl);
  popstateHandler = onPopState;
  window.addEventListener("popstate", popstateHandler);
});

// A button that kept its focus behind a dialog would still act on Enter, and Tab would
// walk through controls the player cannot see.
const panelsInert = computed(() => modalDialogOpen(uiStore));

onUnmounted(() => {
  if (popstateHandler) {
    window.removeEventListener("popstate", popstateHandler);
    popstateHandler = null;
  }
  // The dialog renders in App.vue and would outlive the run it asks about.
  uiStore.hideConfirm();
  // Worker disposal is not this component's job. On a route change the router
  // guard disposes the worker before this tree unmounts; in every other
  // unmount SvgGameRoot.onUnmounted owns disposal (Vue runs the child's
  // onUnmounted before this parent's).
});
</script>

<template>
  <div class="game-screen">
    <SvgGameRoot />

    <div class="layout-passthrough" :inert="panelsInert">
      <GameHud />
      <GameShop />
      <TowerPanel />
      <BasePanel />
      <DebugPanel />
      <WaveGraph />
      <WaveCountdown v-if="gameStore.waveCountdown" />
      <BonusPicker />
      <ProgressivePlacement />
      <MinimapPanel v-if="uiStore.showMinimap" />
      <!-- Shows itself only with an active LLM commander -->
      <EnemyChat />
    </div>

    <!-- The confirm dialog can open over these, from End Run or browser Back -->
    <div class="layout-passthrough" :inert="uiStore.confirmDialog !== null">
      <PauseMenu v-if="uiStore.showPauseMenu" />
      <SkillTree v-if="uiStore.showSkillTree" />
      <StatsPanel v-if="uiStore.showStatsPanel" />
      <HelpDialog v-if="uiStore.showHelpDialog" />
    </div>
  </div>
</template>

<style scoped>
.game-screen {
  position: relative;
  width: 100%;
  height: 100%;
}

/* Groups children for inert without taking part in their positioning. */
.layout-passthrough {
  display: contents;
}
</style>
