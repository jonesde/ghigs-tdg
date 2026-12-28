/**
 * Parses a 3- or 6-digit hex color into its three channels. Alpha forms (#rgba,
 * #rrggbbaa) and anything unparseable return null so callers can fall back
 * instead of painting an invalid value.
 */
export function hexChannels(color: string): [number, number, number] | null {
  const hexDigits = color.trim().replace(/^#/, "");
  const expanded = hexDigits.length === 3 ? hexDigits.replace(/./g, (digit) => digit + digit) : hexDigits;
  if (!/^[0-9a-fA-F]{6}$/.test(expanded)) return null;
  const red = Number.parseInt(expanded.slice(0, 2), 16);
  const green = Number.parseInt(expanded.slice(2, 4), 16);
  const blue = Number.parseInt(expanded.slice(4, 6), 16);
  return [red, green, blue];
}

function relativeLuminance(channels: readonly number[]): number {
  const [red, green, blue] = channels.map((channel) => {
    const share = channel / 255;
    return share <= 0.04045 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

// WCAG contrast ratio, from 1 for equally bright colors to 21. 1 also when a color cannot be parsed.
export function contrastRatio(first: string, second: string): number {
  const firstChannels = hexChannels(first);
  const secondChannels = hexChannels(second);
  if (!firstChannels || !secondChannels) return 1;
  const luminances = [relativeLuminance(firstChannels), relativeLuminance(secondChannels)];
  return (Math.max(...luminances) + 0.05) / (Math.min(...luminances) + 0.05);
}

// A share of 0 is the first color and 1 the second. An unparseable color leaves the first as it is.
export function mixHexColors(first: string, second: string, share: number): string {
  const firstChannels = hexChannels(first);
  const secondChannels = hexChannels(second);
  if (!firstChannels || !secondChannels) return first;
  const mixed = firstChannels.map((channel, index) =>
    Math.round(channel + (secondChannels[index]! - channel) * share)
      .toString(16)
      .padStart(2, "0"),
  );
  return `#${mixed.join("")}`;
}
