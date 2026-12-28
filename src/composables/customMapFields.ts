import { type Ref, ref, watch } from "vue";
import { getGameContent } from "@/content/gameContent.js";

// The parsers take what v-model.number delivers: "" for a cleared input, any number
// otherwise. Undefined means the input is not a value the save may hold.
export function parseMapLevel(input: unknown): number | undefined {
  if (typeof input !== "number" || !Number.isInteger(input)) return undefined;
  return input >= 1 && input <= getGameContent().maps.mapsPerRegion ? input : undefined;
}

// A cleared seed is null, the "Auto" placeholder state.
export function parseMapSeed(input: unknown): number | null | undefined {
  if (input === "" || input === null) return null;
  return typeof input === "number" && Number.isSafeInteger(input) && input >= 0 ? input : undefined;
}

// A number input passes through "" and out-of-range values while it is edited. The
// field holds what the input shows; only a value the parser accepts reaches the save,
// because the next load rejects a save with a damaged entry.
export function useSavedNumberField<SavedValue extends number | null>(
  read: () => SavedValue,
  write: (value: SavedValue) => void,
  parse: (input: unknown) => SavedValue | undefined,
): Ref<unknown> {
  const field = ref<unknown>(read());
  watch(read, (saved) => {
    field.value = saved;
  });
  watch(
    field,
    (input) => {
      const parsed = parse(input);
      if (parsed !== undefined) write(parsed);
    },
    { flush: "sync" },
  );
  return field;
}
