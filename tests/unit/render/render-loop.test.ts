import { afterEach, describe, expect, it, vi } from "vitest";
import { RenderLoop } from "@/render/renderLoop.js";

afterEach(() => vi.restoreAllMocks());

describe("RenderLoop", () => {
  it("runs once per animation frame until stopped, and start is idempotent", () => {
    const renderFrame = vi.fn();
    const loop = new RenderLoop(renderFrame);
    loop.start();
    loop.start();
    globalThis.flushRaf();
    globalThis.flushRaf();
    expect(renderFrame).toHaveBeenCalledTimes(2);
    loop.stop();
    globalThis.flushRaf();
    expect(renderFrame).toHaveBeenCalledTimes(2);
  });

  it("keeps running after frames that throw and logs the error once", () => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    const renderFrame = vi.fn(() => {
      throw new Error("bad frame");
    });
    const loop = new RenderLoop(renderFrame);
    loop.start();
    for (let frame = 0; frame < 5; frame++) globalThis.flushRaf();
    expect(renderFrame).toHaveBeenCalledTimes(5);
    expect(logged).toHaveBeenCalledTimes(1);
    loop.stop();
  });

  it("logs a later error that differs from the last one", () => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    const messages = ["bad frame", "bad frame", "bad texture"];
    const loop = new RenderLoop(() => {
      throw new Error(messages.shift());
    });
    loop.start();
    for (let frame = 0; frame < 3; frame++) globalThis.flushRaf();
    loop.stop();
    expect(logged).toHaveBeenCalledTimes(2);
  });

  it("stays stopped when the frame itself stops it", () => {
    const renderFrame = vi.fn(() => loop.stop());
    const loop = new RenderLoop(renderFrame);
    loop.start();
    globalThis.flushRaf();
    globalThis.flushRaf();
    expect(renderFrame).toHaveBeenCalledTimes(1);
  });
});
