// Which renderer draws the moving world. ?renderer=svg on any app URL picks the
// SVG entity managers for the rest of the browser session (comparison and
// debugging); ?renderer=webgl switches back. Read at app start because the router
// drops the query string before the lazily loaded game screen mounts.
const storageKey = "ghigs.renderer";

export function captureRendererChoice(search: string): void {
  const requested = new URLSearchParams(search).get("renderer");
  if (requested !== "svg" && requested !== "webgl") return;
  try {
    sessionStorage.setItem(storageKey, requested);
  } catch {
    // Storage blocked: the choice simply does not persist.
  }
}

export function svgRendererForced(): boolean {
  try {
    return sessionStorage.getItem(storageKey) === "svg";
  } catch {
    return false;
  }
}
