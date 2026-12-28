<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from "vue";
import { useUiStore } from "@/stores/ui.js";

// The in-game HUD draws its own toast, so the screens outside a run mount this one.
const uiStore = useUiStore();
const notificationVisible = ref(false);
let notificationCheckId: ReturnType<typeof setInterval> | null = null;

function shouldShowNotification(): boolean {
  const notification = uiStore.notification;
  if (!notification) return false;
  if (Date.now() > notification.expires) {
    uiStore.hideNotification();
    return false;
  }
  return true;
}

watch(
  () => uiStore.notification,
  () => {
    notificationVisible.value = shouldShowNotification();
  },
  { immediate: true },
);

onMounted(() => {
  notificationCheckId = setInterval(() => {
    notificationVisible.value = shouldShowNotification();
  }, 200);
});

onUnmounted(() => {
  if (notificationCheckId !== null) clearInterval(notificationCheckId);
});
</script>

<template>
  <Teleport to="body">
    <div v-if="notificationVisible" class="menu-notification">{{ uiStore.notification?.message }}</div>
  </Teleport>
</template>

<style scoped>
.menu-notification {
  position: fixed;
  top: 16px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 400;
  background: var(--color-panel);
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 8px 16px;
  color: var(--color-text);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}
</style>
