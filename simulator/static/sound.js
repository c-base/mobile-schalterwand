// All audio stays off until a user gesture. Only the simulator's own WAVs
// and explicitly local English system voices are eligible for playback.
window.BoardAudio = class BoardAudio {
  constructor() {
    this.queue = [];
    this.buffers = new Map();
    this.volume = 65;
    this.muted = false;
    this.revision = 0;
    window.addEventListener("pagehide", () => this.save());
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) this.save();
    });
  }

  async restore() {
    try {
      const response = await fetch("/preferences", { cache: "no-store" });
      if (!response.ok) return;
      const { volume, muted } = await response.json();
      if (!this.revision) {
        this.volume = volume;
        this.muted = muted;
        this.applyVolume();
      }
    } catch {
      // In-memory controls still work if storage is unavailable.
    }
  }

  async save() {
    if (!this.dirty) return;
    clearTimeout(this.timer);
    this.dirty = false;
    const revision = this.revision;
    try {
      const response = await fetch("/preferences", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        keepalive: true,
        body: JSON.stringify({ volume: this.volume, muted: this.muted }),
      });
      if (!response.ok) throw Error("Could not save simulator volume");
    } catch (error) {
      if (revision === this.revision) this.dirty = true;
      console.warn(error);
    }
  }

  setVolume(value) {
    if (!Number.isFinite(value)) return;
    this.volume = Math.max(0, Math.min(100, Math.round(value)));
    this.changed();
  }

  setMuted(muted) {
    this.muted = Boolean(muted);
    this.changed();
  }

  changed() {
    this.revision++;
    this.dirty = true;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.save(), 140);
    this.applyVolume();
  }

  get gain() {
    // At 65% the master is 0.13. Full scale is limited to 0.20.
    return this.muted ? 0 : this.volume * 0.002;
  }

  applyVolume() {
    if (!this.ctx) return;
    if (!this.gain) {
      this.stop();
    } else if (this.output) {
      this.output.gain.setTargetAtTime(this.gain, this.ctx.currentTime, 0.012);
      // The local system fallback cannot be connected to the Web Audio bus.
      // Restart only its current line, at the new level, after a knob drag.
      if (this.current?.utterance || this.speechTimer) this.deferSpeech(100);
    } else if (this.state) {
      this.update({ ...this.state, events: [] });
    }
  }

  async enable() {
    const ctx = (this.ctx ??= new AudioContext());
    try {
      await ctx.resume();
    } catch (error) {
      if (this.ctx === ctx) this.disable();
      throw error;
    }
    if (this.ctx === ctx && this.state) this.update({ ...this.state, events: [] });
  }

  disable() {
    this.stop();
    this.ctx?.close();
    this.ctx = null;
  }

  interruptSpeech() {
    clearTimeout(this.speechTimer);
    this.speechTimer = null;
    const old = this.current;
    this.current = null;
    old?.abort.abort();
    old?.source?.stop();
    if (old?.utterance) window.speechSynthesis.cancel();
    this.ambient?.gain.setTargetAtTime(1, this.ctx.currentTime, 0.1);
  }

  clearSpeech() {
    this.queue.length = 0;
    this.interruptSpeech();
  }

  deferSpeech(delay) {
    if (this.current) this.queue.unshift(this.current.id);
    this.interruptSpeech();
    this.speechTimer = setTimeout(() => {
      this.speechTimer = null;
      this.speak();
    }, delay);
  }

  stop() {
    this.clearSpeech();
    this.hum?.stop();
    this.rotor?.stop();
    this.output?.disconnect();
    this.analyzers = null;
    this.testingUntil = 0;
    this.output = this.ambient = this.hum = this.rotor = null;
  }

  start() {
    const ctx = this.ctx;
    this.output = ctx.createGain();
    this.output.gain.value = this.gain;
    this.output.connect(ctx.destination);
    const splitter = ctx.createChannelSplitter(2);
    this.output.connect(splitter);
    this.analyzers = [0, 1].map((channel) => {
      const analyzer = ctx.createAnalyser();
      analyzer.fftSize = 1024;
      splitter.connect(analyzer, channel);
      return analyzer;
    });
    this.samples = new Float32Array(1024);
    this.bus = ctx.createWaveShaper();
    this.bus.curve = new Float32Array([-1, 0, 1]); // clamp before master gain
    this.bus.connect(this.output);
    this.program = ctx.createGain();
    this.program.connect(this.bus);
    this.ambient = ctx.createGain();
    this.ambient.connect(this.program);
    this.hum = ctx.createOscillator();
    this.rotor = ctx.createOscillator();
    this.level = ctx.createGain();
    this.level.gain.value = 0;
    this.level.connect(this.ambient);
    this.hum.connect(this.pan(-0.55)).connect(this.level);
    this.rotor.connect(this.pan(0.55)).connect(this.level);
    this.hum.start();
    this.rotor.start();
  }

  pan(value) {
    const panner = this.ctx.createStereoPanner();
    panner.pan.value = value;
    return panner;
  }

  levels() {
    if (!this.analyzers || !this.gain || this.ctx.state !== "running") return [0, 0];
    return this.analyzers.map((analyzer) => {
      analyzer.getFloatTimeDomainData(this.samples);
      let sum = 0;
      for (const sample of this.samples) sum += sample * sample;
      return Math.min(1, Math.sqrt(sum / this.samples.length) * 28);
    });
  }

  async test(id) {
    if (!["SPK_L", "SPK_R"].includes(id) || !this.gain || this.state?.paused ||
        (!this.state?.connected && this.state?.source !== "watch"))
      return false;
    await this.enable();
    if (!this.output) return false;
    const now = this.ctx.currentTime;
    if (now < this.testingUntil) return false;
    this.testingUntil = now + 0.65;
    this.deferSpeech(660);
    // Isolate the selected channel while keeping the master and limiter active.
    this.program.gain.cancelScheduledValues(now);
    this.program.gain.setTargetAtTime(0, now, 0.005);
    this.program.gain.setTargetAtTime(1, this.testingUntil, 0.02);
    this.tone(
      [id === "SPK_L" ? 415 : 523, 493, 0.55, 0.28],
      id === "SPK_L" ? -1 : 1,
      this.bus,
      now + 0.04,
      0.27,
    );
    return true;
  }

  effect(key) {
    // Frequency sweep, duration, level. The relay uses a short percussive decay.
    const cue = {
      relay_click: [1100, 190, 0.046, 0.22],
      confirm: [435, 660, 0.16, 0.12],
      reject: [290, 190, 0.14, 0.1],
      impact_soft: [132, 58, 1, 0.17],
      bus_drop: [221, 80, 0.55, 0.11],
      aux_spinup: [95, 235, 0.93, 0.1],
      drive_spindown: [288, 70, 1.3, 0.11],
      caution: [400, 365, 0.25, 0.085],
      limit_warning: [300, 330, 0.33, 0.09],
      verified: [385, 770, 0.62, 0.13],
      fail_decay: [172, 65, 1.5, 0.15],
    }[key];
    if (cue) {
      const side = { aux_spinup: 0.65, drive_spindown: -0.65, bus_drop: 0.35 }[key] || 0;
      this.tone(cue, side, this.program, this.ctx.currentTime);
    }
  }

  tone(cue, side, destination, t, hold = 0) {
    const [from, to, duration, volume] = cue;
    const ctx = this.ctx;
    const tone = ctx.createOscillator(),
      envelope = ctx.createGain();
    tone.type = duration < 0.05 ? "triangle" : "sine";
    tone.frequency.setValueAtTime(from, t).exponentialRampToValueAtTime(to, t + duration);
    envelope.gain.setValueAtTime(0, t).linearRampToValueAtTime(volume, t + 0.004);
    if (hold) envelope.gain.setValueAtTime(volume, t + hold);
    envelope.gain.exponentialRampToValueAtTime(0.0001, t + duration);
    tone.connect(envelope).connect(this.pan(side)).connect(destination);
    tone.start(t);
    tone.stop(t + duration);
  }

  async speak() {
    if (this.current || this.speechTimer || !this.queue.length || !this.output) return;
    if (this.ctx.currentTime < this.testingUntil) {
      this.deferSpeech(100);
      return;
    }
    const ctx = this.ctx,
      id = this.queue.shift();
    const job = (this.current = { id, abort: new AbortController() });
    const done = () => {
      if (job !== this.current) return;
      this.current = null;
      this.ambient.gain.setTargetAtTime(1, ctx.currentTime, 0.14);
      this.speak();
    };
    const text = this.state.lines[id];
    const rate = this.state.speed > 1 ? 1.16 : 1;
    this.ambient.gain.setTargetAtTime(0.2, ctx.currentTime, 0.04);
    try {
      if (!this.buffers.has(text)) {
        const url = "/voice/" + encodeURIComponent(id) + ".wav";
        const response = await fetch(url, { signal: job.abort.signal, redirect: "error", cache: "no-store" });
        if (!response.ok) throw Error("Missing narration");
        const audio = await ctx.decodeAudioData(await response.arrayBuffer());
        if (job !== this.current) return;
        this.buffers.set(text, audio);
      }
      const source = (job.source = ctx.createBufferSource());
      source.buffer = this.buffers.get(text);
      source.playbackRate.value = rate;
      source.connect(this.program);
      source.onended = done;
      source.start();
    } catch {
      if (job !== this.current) return;
      const synth = window.speechSynthesis;
      const voice = synth?.getVoices().find((v) => v.localService && /^en\b/i.test(v.lang));
      if (!voice) return done();
      const line = (job.utterance = new SpeechSynthesisUtterance(text));
      Object.assign(line, { voice, rate, volume: this.gain, onend: done, onerror: done });
      synth.speak(line);
    }
  }

  directive({ phase, activeRole, verify, reserve, isolated, reduced, trim }) {
    // Board prompts are abbreviated on screen. Resume with their spoken IDs.
    return {
      IDLE: "D003",
      ORIENTATION: "D010",
      RESET: {
        start: "reset_start",
        reserve_bus: "reset_reserve",
        drive_isolate: "reset_isolate",
        thermal_trim: "reset_trim",
        verify: "reset_verify",
      }[activeRole],
      TRANSFER: reserve ? "D160" : "D110",
      ISOLATE: isolated ? "D160" : "D120",
      REGULATE: reduced || trim === 60 ? "D133" : "D130",
      VERIFY: verify ? "verify_held" : "D141",
      CHECK: "D142",
      WIN: "D200",
      FAIL: "D210",
    }[phase];
  }

  update(state) {
    const last = this.state;
    this.state = state;
    if (!this.ctx || !this.gain) return;
    if (state.source === "watch") {
      if (last?.source !== "watch" || last.generation !== state.generation) this.stop();
      if (!this.output) this.start();
      // The ambience level starts at zero. Only a speaker test can make sound.
      return;
    }
    if (state.generation !== last?.generation || state.paused || !state.connected) this.stop();
    if (state.paused || !state.connected) return;
    const opening = !this.output;
    if (opening) this.start();
    const now = this.ctx.currentTime;
    const base = 86 + state.power * 0.4;
    this.hum.frequency.setTargetAtTime(base, now, 0.15);
    this.rotor.frequency.setTargetAtTime(base + 0.25 + state.strain / 75, now, 0.15);
    this.level.gain.setTargetAtTime(state.phase === "FAIL" ? 0 : 0.012 + state.strain * 0.00017, now, 0.1);
    if (last?.speed !== state.speed) this.clearSpeech();
    for (const id of state.events) {
      if (id === "clear") this.clearSpeech();
      else if (!state.lines[id]) this.effect(id);
      else if (id !== this.current?.id && !this.queue.includes(id)) this.queue.push(id);
    }
    if ((opening || last?.speed !== state.speed) && !this.queue.length) {
      const key = this.directive(state);
      if (key) this.queue.push(key);
    }
    // At fast-forward speed, guidance must not trail a previous phase.
    if (state.speed > 1 && this.queue.length > 1) {
      const result = this.queue.find((id) => id === "D200" || id === "D210");
      this.queue = [result || this.queue.at(-1)];
    }
    this.speak();
  }
};
