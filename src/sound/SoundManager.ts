// Lightweight WebAudio synth — no external assets needed.

import type { SoundName } from "@/sim/HostBindings.js";

interface ToneVoice {
  // Offset from the trigger, so one sound can be a short phrase of notes.
  delaySeconds?: number;
  oscillatorType: OscillatorType;
  frequencyStart: number;
  frequencyEnd: number;
  durationSeconds: number;
  gainPeak: number;
  lowpassHz: number;
  noiseGain: number;
}

const GAIN_ATTACK_SECONDS = 0.008;
// At 8x a full board can ask for hundreds of shots a second. A repeat of the same
// sound inside its interval is dropped, and the voice cap drops anything past it,
// so the mix stays readable and the audio thread stays light.
const MIN_REPEAT_SECONDS: Partial<Record<SoundName, number>> = { base_hit: 0.12, sell: 0.05, place: 0.05 };
const SHOOT_REPEAT_SECONDS = 0.045;
const MAX_LIVE_VOICES = 28;
const PITCH_JITTER = 0.05;
const MASTER_GAIN = 0.9;
const NOISE_BUFFER_SECONDS = 0.25;
const SILENT_GAIN = 0.0001;
const RELEASE_GAIN = 0.001;
const UNLOCK_EVENTS = ["pointerdown", "pointerup", "keydown"] as const;

const PHRASES: Partial<Record<SoundName, ToneVoice[]>> = {
  upgrade: [
    {
      oscillatorType: "triangle",
      frequencyStart: 392,
      frequencyEnd: 392,
      durationSeconds: 0.08,
      gainPeak: 0.035,
      lowpassHz: 2000,
      noiseGain: 0,
    },
    {
      delaySeconds: 0.06,
      oscillatorType: "triangle",
      frequencyStart: 587,
      frequencyEnd: 587,
      durationSeconds: 0.12,
      gainPeak: 0.035,
      lowpassHz: 2400,
      noiseGain: 0,
    },
  ],
  wave_clear: [
    {
      oscillatorType: "sine",
      frequencyStart: 523,
      frequencyEnd: 523,
      durationSeconds: 0.14,
      gainPeak: 0.03,
      lowpassHz: 3000,
      noiseGain: 0,
    },
    {
      delaySeconds: 0.09,
      oscillatorType: "sine",
      frequencyStart: 659,
      frequencyEnd: 659,
      durationSeconds: 0.14,
      gainPeak: 0.03,
      lowpassHz: 3000,
      noiseGain: 0,
    },
    {
      delaySeconds: 0.18,
      oscillatorType: "sine",
      frequencyStart: 784,
      frequencyEnd: 784,
      durationSeconds: 0.26,
      gainPeak: 0.03,
      lowpassHz: 3000,
      noiseGain: 0,
    },
  ],
  boss_spawn: [
    {
      oscillatorType: "sawtooth",
      frequencyStart: 98,
      frequencyEnd: 92,
      durationSeconds: 0.55,
      gainPeak: 0.03,
      lowpassHz: 420,
      noiseGain: 0,
    },
    {
      delaySeconds: 0.05,
      oscillatorType: "sawtooth",
      frequencyStart: 147,
      frequencyEnd: 139,
      durationSeconds: 0.5,
      gainPeak: 0.02,
      lowpassHz: 520,
      noiseGain: 0,
    },
  ],
  last_stand: [
    {
      oscillatorType: "sine",
      frequencyStart: 110,
      frequencyEnd: 40,
      durationSeconds: 0.6,
      gainPeak: 0.08,
      lowpassHz: 300,
      noiseGain: 0.05,
    },
    {
      delaySeconds: 0.02,
      oscillatorType: "triangle",
      frequencyStart: 880,
      frequencyEnd: 220,
      durationSeconds: 0.35,
      gainPeak: 0.025,
      lowpassHz: 2600,
      noiseGain: 0,
    },
  ],
};

const TONE_VOICES: Record<Exclude<SoundName, "upgrade" | "wave_clear" | "boss_spawn" | "last_stand">, ToneVoice> = {
  shoot_basic: {
    oscillatorType: "triangle",
    frequencyStart: 392,
    frequencyEnd: 220,
    durationSeconds: 0.07,
    gainPeak: 0.035,
    lowpassHz: 900,
    noiseGain: 0,
  },
  shoot_sniper: {
    oscillatorType: "sine",
    frequencyStart: 140,
    frequencyEnd: 55,
    durationSeconds: 0.12,
    gainPeak: 0.04,
    lowpassHz: 400,
    noiseGain: 0,
  },
  shoot_cannon: {
    oscillatorType: "sine",
    frequencyStart: 70,
    frequencyEnd: 32,
    durationSeconds: 0.22,
    gainPeak: 0.05,
    lowpassHz: 180,
    noiseGain: 0.04,
  },
  shoot_ice: {
    oscillatorType: "sine",
    frequencyStart: 520,
    frequencyEnd: 360,
    durationSeconds: 0.16,
    gainPeak: 0.03,
    lowpassHz: 1200,
    noiseGain: 0,
  },
  shoot_lightning: {
    oscillatorType: "triangle",
    frequencyStart: 680,
    frequencyEnd: 180,
    durationSeconds: 0.05,
    gainPeak: 0.03,
    lowpassHz: 1400,
    noiseGain: 0.03,
  },
  shoot_railgun: {
    oscillatorType: "sine",
    frequencyStart: 320,
    frequencyEnd: 90,
    durationSeconds: 0.09,
    gainPeak: 0.035,
    lowpassHz: 700,
    noiseGain: 0,
  },
  shoot_shotgunTank: {
    oscillatorType: "triangle",
    frequencyStart: 160,
    frequencyEnd: 70,
    durationSeconds: 0.09,
    gainPeak: 0.04,
    lowpassHz: 500,
    noiseGain: 0,
  },
  shoot_sturdyWall: {
    oscillatorType: "sine",
    frequencyStart: 90,
    frequencyEnd: 50,
    durationSeconds: 0.06,
    gainPeak: 0.03,
    lowpassHz: 250,
    noiseGain: 0,
  },
  place: {
    oscillatorType: "triangle",
    frequencyStart: 220,
    frequencyEnd: 160,
    durationSeconds: 0.09,
    gainPeak: 0.04,
    lowpassHz: 600,
    noiseGain: 0,
  },
  sell: {
    oscillatorType: "triangle",
    frequencyStart: 300,
    frequencyEnd: 180,
    durationSeconds: 0.1,
    gainPeak: 0.035,
    lowpassHz: 700,
    noiseGain: 0,
  },
  cancel: {
    oscillatorType: "sine",
    frequencyStart: 160,
    frequencyEnd: 110,
    durationSeconds: 0.07,
    gainPeak: 0.025,
    lowpassHz: 500,
    noiseGain: 0,
  },
  base_hit: {
    oscillatorType: "sine",
    frequencyStart: 55,
    frequencyEnd: 30,
    durationSeconds: 0.28,
    gainPeak: 0.06,
    lowpassHz: 160,
    noiseGain: 0,
  },
  boss_die: {
    oscillatorType: "sine",
    frequencyStart: 70,
    frequencyEnd: 28,
    durationSeconds: 0.5,
    gainPeak: 0.07,
    lowpassHz: 200,
    noiseGain: 0,
  },
};

export class SoundManager {
  audioContext: AudioContext | null;
  enabled: boolean;
  private noiseBuffer: AudioBuffer | null;
  // Every voice feeds one compressor before the speakers, so a burst of sounds
  // levels out instead of clipping.
  private masterBus: AudioNode | null = null;
  private lastPlayedAt = new Map<SoundName, number>();
  private liveVoices = 0;
  private disposed = false;

  // Browsers start audio only from a user gesture, and the sim asks for sounds from
  // worker messages. The first gesture on the window starts the context instead.
  constructor() {
    this.audioContext = null;
    this.enabled = true;
    this.noiseBuffer = null;
    for (const type of UNLOCK_EVENTS) window.addEventListener(type, this.unlock, true);
  }

  // A muted player opens no context, and a touch pointerdown is not yet a gesture the
  // browser accepts (its pointerup is), so the listeners stay until the context runs.
  private unlock = (): void => {
    if (!this.enabled) return;
    this.ensure();
    if (this.audioContext?.state === "running") this.removeUnlockListeners();
  };

  private removeUnlockListeners(): void {
    for (const type of UNLOCK_EVENTS) window.removeEventListener(type, this.unlock, true);
  }

  private output(audioContext: AudioContext): AudioNode {
    if (this.masterBus) return this.masterBus;
    if (typeof audioContext.createDynamicsCompressor !== "function") {
      this.masterBus = audioContext.destination;
      return this.masterBus;
    }
    const compressor = audioContext.createDynamicsCompressor();
    compressor.threshold.value = -18;
    compressor.knee.value = 12;
    compressor.ratio.value = 6;
    compressor.attack.value = 0.003;
    compressor.release.value = 0.15;
    const master = audioContext.createGain();
    master.gain.value = MASTER_GAIN;
    compressor.connect(master);
    master.connect(audioContext.destination);
    this.masterBus = compressor;
    return compressor;
  }

  ensure(): void {
    if (this.disposed) return;
    if (!this.audioContext) {
      try {
        // biome-ignore lint/suspicious/noExplicitAny: webkitAudioContext fallback for older browsers
        this.audioContext = new (window.AudioContext || (window as any).webkitAudioContext)();
      } catch {
        this.enabled = false;
      }
    }
    if (this.audioContext && this.audioContext.state === "suspended") {
      // Leaving the run closes the context, which rejects a resume still waiting for a gesture.
      this.audioContext.resume().catch(() => {});
    }
  }

  play(name: SoundName): void {
    if (!this.enabled) return;
    this.ensure();
    // The clock of a suspended context stands still, so everything queued on it would
    // play at once when it resumes.
    if (this.audioContext?.state !== "running") return;
    const audioContext = this.audioContext;
    const now = audioContext.currentTime;
    const minRepeat = MIN_REPEAT_SECONDS[name] ?? (name.startsWith("shoot_") ? SHOOT_REPEAT_SECONDS : 0);
    const lastAt = this.lastPlayedAt.get(name);
    if (lastAt !== undefined && now - lastAt < minRepeat) return;
    const phrase = PHRASES[name] ?? [TONE_VOICES[name as keyof typeof TONE_VOICES]];
    if (this.liveVoices + phrase.length > MAX_LIVE_VOICES) return;
    this.lastPlayedAt.set(name, now);
    const pitch = 1 + (Math.random() * 2 - 1) * PITCH_JITTER;
    for (const voice of phrase) this.playTone(audioContext, now + (voice.delaySeconds ?? 0), voice, pitch);
  }

  private playTone(audioContext: AudioContext, startAt: number, voice: ToneVoice, pitch: number): void {
    const oscillator = audioContext.createOscillator();
    const toneFilter = audioContext.createBiquadFilter();
    const toneGain = audioContext.createGain();
    oscillator.connect(toneFilter);
    toneFilter.connect(toneGain);
    toneGain.connect(this.output(audioContext));
    oscillator.type = voice.oscillatorType;
    toneFilter.type = "lowpass";
    toneFilter.frequency.value = voice.lowpassHz;
    oscillator.frequency.setValueAtTime(voice.frequencyStart * pitch, startAt);
    oscillator.frequency.exponentialRampToValueAtTime(voice.frequencyEnd * pitch, startAt + voice.durationSeconds);
    toneGain.gain.setValueAtTime(SILENT_GAIN, startAt);
    toneGain.gain.linearRampToValueAtTime(voice.gainPeak, startAt + GAIN_ATTACK_SECONDS);
    toneGain.gain.exponentialRampToValueAtTime(RELEASE_GAIN, startAt + voice.durationSeconds);
    this.liveVoices++;
    oscillator.onended = () => {
      this.liveVoices = Math.max(0, this.liveVoices - 1);
    };
    oscillator.start(startAt);
    oscillator.stop(startAt + voice.durationSeconds);
    if (voice.noiseGain > 0) this.playNoise(audioContext, startAt, voice);
  }

  dispose(): void {
    this.disposed = true;
    this.removeUnlockListeners();
    if (this.audioContext) {
      this.audioContext.close();
      this.audioContext = null;
    }
    this.masterBus = null;
    this.liveVoices = 0;
    this.lastPlayedAt.clear();
    this.noiseBuffer = null;
  }

  private playNoise(audioContext: AudioContext, now: number, voice: ToneVoice): void {
    const noiseSource = audioContext.createBufferSource();
    const noiseFilter = audioContext.createBiquadFilter();
    const noiseGain = audioContext.createGain();
    noiseSource.buffer = this.sharedNoiseBuffer(audioContext);
    noiseSource.connect(noiseFilter);
    noiseFilter.connect(noiseGain);
    noiseGain.connect(this.output(audioContext));
    noiseFilter.type = "lowpass";
    noiseFilter.frequency.value = voice.lowpassHz;
    noiseGain.gain.setValueAtTime(SILENT_GAIN, now);
    noiseGain.gain.linearRampToValueAtTime(voice.noiseGain, now + GAIN_ATTACK_SECONDS);
    noiseGain.gain.exponentialRampToValueAtTime(RELEASE_GAIN, now + voice.durationSeconds);
    noiseSource.start(now);
    noiseSource.stop(now + voice.durationSeconds);
  }

  private sharedNoiseBuffer(audioContext: AudioContext): AudioBuffer {
    if (this.noiseBuffer) return this.noiseBuffer;
    const sampleRate = audioContext.sampleRate || 44100;
    const frameCount = Math.max(1, Math.floor(sampleRate * NOISE_BUFFER_SECONDS));
    const buffer = audioContext.createBuffer(1, frameCount, sampleRate);
    const samples = buffer.getChannelData(0);
    for (let sampleIndex = 0; sampleIndex < samples.length; sampleIndex++) {
      samples[sampleIndex] = Math.random() * 2 - 1;
    }
    this.noiseBuffer = buffer;
    return buffer;
  }
}
