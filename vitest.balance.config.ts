import { resolve } from "node:path";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

// Opt-in headless balance runs (npm run balance). Kept out of the default suite
// because a full 100-wave matrix takes minutes, not seconds.
export default defineConfig({
  plugins: [vue()],
  resolve: { alias: { "@": resolve(__dirname, "src") } },
  test: {
    setupFiles: ["./tests/setup.ts"],
    include: ["tests/balance/**/*.balance.ts"],
    globals: true,
    environment: "node",
    testTimeout: 3_600_000,
    hookTimeout: 120_000,
  },
});
