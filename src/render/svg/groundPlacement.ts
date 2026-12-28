import type { ViewRect } from "./viewBoxTween.js";

// The terrain is painted once per zoom level as its own compositor layer, and the camera moves
// that layer. Changing a view box instead would repaint every texture on each frame of a pan.

// How long the zoom rests before the terrain is painted again at the new scale.
export const groundRepaintDelayMs = 150;
// Beyond these factors a zoom in progress would look blurred, or would hold far more layer
// memory than the screen needs, so the terrain is painted again at once.
const largestStretch = 1.8;
const smallestStretch = 0.6;

// Screen pixels per world unit of a view rectangle shown with `xMidYMid meet`.
export function viewScale(viewRect: ViewRect | null, viewportWidth: number, viewportHeight: number): number {
  if (!viewRect || viewRect.width <= 0 || viewRect.height <= 0) return 0;
  return Math.min(viewportWidth / viewRect.width, viewportHeight / viewRect.height);
}

export function needsRepaintAtOnce(scale: number, paintedScale: number): boolean {
  if (paintedScale <= 0) return true;
  const stretch = scale / paintedScale;
  return stretch > largestStretch || stretch < smallestStretch;
}

// CSS box and transform that put the map rectangle where the view box puts it in the SVGs above.
export function groundLayerStyle(
  mapRect: ViewRect | null,
  viewRect: ViewRect | null,
  viewportWidth: number,
  viewportHeight: number,
  paintedScale: number,
): Record<string, string> {
  const scale = viewScale(viewRect, viewportWidth, viewportHeight);
  if (!mapRect || !viewRect || scale <= 0 || paintedScale <= 0) return { visibility: "hidden" };
  const marginX = (viewportWidth - viewRect.width * scale) / 2;
  const marginY = (viewportHeight - viewRect.height * scale) / 2;
  const left = marginX + (mapRect.originX - viewRect.originX) * scale;
  const top = marginY + (mapRect.originY - viewRect.originY) * scale;
  return {
    width: `${mapRect.width * paintedScale}px`,
    height: `${mapRect.height * paintedScale}px`,
    transform: `translate(${left}px, ${top}px) scale(${scale / paintedScale})`,
  };
}
