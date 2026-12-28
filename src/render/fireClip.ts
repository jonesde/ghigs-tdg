// The turret frame that shows at a time after a shot. A clip is authored rest, discharge, settle
// and plays discharge, settle, rest, each for the same share of its duration, so the discharge
// shows together with the muzzle flash. Both renderers call this, or one set of durations in the
// theme files could not fit both.
export function fireClipFrameIndex(elapsedSeconds: number, duration: number, frameCount: number): number {
  if (duration <= 0 || frameCount === 0 || elapsedSeconds >= duration) return 0;
  return (1 + Math.floor((elapsedSeconds / duration) * frameCount)) % frameCount;
}
