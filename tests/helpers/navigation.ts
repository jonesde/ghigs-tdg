import { vi } from "vitest";
import type { Router } from "vue-router";

// Starting a map can load a theme file first, which takes as long as the machine is busy,
// so a fixed wait fails at random.
export async function waitForPath(router: Router, path: string): Promise<void> {
  await vi.waitUntil(() => router.currentRoute.value.path === path, { timeout: 4000 });
}
