import { dispatchCommand } from "@/sim/commandBus.js";

// Handlers for the targeting mode select of the tower and base panels.
export function useTargetingSelect() {
  let openedByPointer = false;

  function onTargetingPointerDown(): void {
    openedByPointer = true;
  }

  function onTargetingKeyDown(): void {
    openedByPointer = false;
  }

  function onTargetingChange(event: Event): void {
    const select = event.target as HTMLSelectElement;
    dispatchCommand({ commandId: 0, type: "action:setTargeting", mode: select.value });
    // A focused select takes the letter keys to find an option, so after a mouse pick the
    // keyboard goes back to the game. Someone stepping through with the arrows stays on it.
    if (openedByPointer) select.blur();
  }

  return { onTargetingPointerDown, onTargetingKeyDown, onTargetingChange };
}
