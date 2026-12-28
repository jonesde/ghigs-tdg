// Drives one callback per animation frame until stopped. A frame that throws must not
// end the loop: SvgGameRoot acks snapshots from it, and without acks the worker stops
// posting. The error is logged once, because the same fault usually repeats 60 times a
// second.
export class RenderLoop {
  private frameHandle: number | null = null;
  private running = false;
  private errorLogged = false;

  constructor(private readonly renderFrame: () => void) {}

  start(): void {
    if (this.running) return;
    this.running = true;
    this.frameHandle = requestAnimationFrame(this.runFrame);
  }

  stop(): void {
    this.running = false;
    if (this.frameHandle !== null) cancelAnimationFrame(this.frameHandle);
    this.frameHandle = null;
  }

  private runFrame = (): void => {
    if (!this.running) return;
    try {
      this.renderFrame();
    } catch (error) {
      if (!this.errorLogged) console.error("Render frame failed", error);
      this.errorLogged = true;
    } finally {
      if (this.running) this.frameHandle = requestAnimationFrame(this.runFrame);
    }
  };
}
