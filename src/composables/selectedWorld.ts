import { useMapThemeStore } from "@/stores/mapTheme.js";
import { useUiStore } from "@/stores/ui.js";

export function notifyWorldUnavailable(): void {
  useUiStore().showNotification("The world could not be loaded. Check the connection and try again.");
}

// Call before generating a map to play. The map, the worker, and the saved progress all come
// from the active world, so when this is false another world would stand in for the selected one.
export async function loadSelectedWorld(): Promise<boolean> {
  if (await useMapThemeStore().ensureActiveTheme()) return true;
  notifyWorldUnavailable();
  return false;
}
