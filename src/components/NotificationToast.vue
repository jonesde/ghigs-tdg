<script setup lang="ts">
import { onUnmounted, watch } from "vue";
import { useUiStore } from "@/stores/ui.js";

// Mounted once, in App.vue, so a notice raised on any screen or behind any dialog is seen.
// The region is there without a notice too: a screen reader announces a change inside a
// region it already knows, not a region that arrives with its text.
const uiStore = useUiStore();

// uiStore.showNotification stamps an absolute expiry, so one timer per notice
// replaces polling the store.
let expiryTimer: number | null = null;

function clearExpiryTimer(): void {
  if (expiryTimer !== null) clearTimeout(expiryTimer);
  expiryTimer = null;
}

watch(
  () => uiStore.notification,
  (notification) => {
    clearExpiryTimer();
    if (!notification) return;
    // hideNotification also brings up the next waiting notice, which restarts this watcher.
    expiryTimer = window.setTimeout(() => uiStore.hideNotification(), Math.max(0, notification.expires - Date.now()));
  },
  { immediate: true },
);

onUnmounted(clearExpiryTimer);
</script>

<template>
  <div class="notification-region" role="status" aria-live="polite">
    <transition name="notification" mode="out-in">
      <div v-if="uiStore.notification" :key="uiStore.notification.message" class="notification-toast">
        {{ uiStore.notification.message }}
      </div>
    </transition>
  </div>
</template>

<style scoped>
.notification-region {
  position: fixed;
  /* Clears the HUD bar in a run; the menus use the token's default. */
  top: calc(var(--hud-height) + 8px);
  left: 0;
  right: 0;
  display: flex;
  justify-content: center;
  padding: 0 12px;
  /* Above every dialog, and never in the way of a click on one. */
  z-index: 1000;
  pointer-events: none;
}

.notification-toast {
  background: var(--color-panel);
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 6px 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
  font-size: var(--font-md);
  font-weight: 500;
  color: var(--color-text);
}

.notification-enter-active {
  transition: opacity 0.2s ease;
}

.notification-leave-active {
  transition: opacity 0.3s ease;
}

.notification-enter-from,
.notification-leave-to {
  opacity: 0;
}
</style>
