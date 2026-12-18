// All audio stays off until a user gesture. Only the simulator's own WAVs
// and explicitly local English system voices are eligible for playback.
window.BoardAudio = class BoardAudio {
  constructor() {
    this.queue = [];
    this.buffers = new Map();
  }

  async enable() {
    const ctx = this.ctx ??= new AudioContext();
    try {
      await ctx.resume();
    } catch (error) {
      if (this.ctx === ctx) this.disable();
      throw error;
    }
    if (this.ctx === ctx && this.state) this.update({...this.state, events: []});
  }

  disable() {
    this.stop();
    this.ctx?.close();
    this.ctx = null;
  }

  clearSpeech() {
    this.queue.length = 0;
    const old = this.current;
    this.current = null;
    old?.abort.abort();
    old?.source?.stop();
    if (old?.utterance) window.speechSynthesis.cancel();
    this.ambient?.gain.setTargetAtTime(1, this.ctx.currentTime, 0.1);
  }

  stop() {
    this.clearSpeech();
    this.hum?.stop();
    this.rotor?.stop();
    this.output?.disconnect();
    this.output = this.ambient = this.hum = this.rotor = null;
  }

  start() {
    const ctx = this.ctx;
    this.output = ctx.createGain();
    this.output.gain.value = 0.13;
    this.output.connect(ctx.destination);
    this.bus = ctx.createWaveShaper();
    this.bus.curve = new Float32Array([-1, 0, 1]); // clamp before master gain
    this.bus.connect(this.output);
    this.ambient = ctx.createGain();
    this.ambient.connect(this.bus);
    this.hum = ctx.createOscillator();
    this.rotor = ctx.createOscillator();
    this.level = ctx.createGain();
    this.level.gain.value = 0;
    this.hum.connect(this.level).connect(this.ambient);
    this.rotor.connect(this.level);
    this.hum.start();
    this.rotor.start();
  }

  effect(key) {
    // Frequency sweep, duration, level. The relay uses a short percussive decay.
    const cue = {
      relay_click: [1100, 190, .046, .22], confirm: [435, 660, .16, .12],
      reject: [290, 190, .14, .10], impact_soft: [132, 58, 1, .17],
      bus_drop: [221, 80, .55, .11], aux_spinup: [95, 235, .93, .10],
      drive_spindown: [288, 70, 1.3, .11], caution: [400, 365, .25, .085],
      limit_warning: [300, 330, .33, .09], verified: [385, 770, .62, .13],
      fail_decay: [172, 65, 1.5, .15],
    }[key];
    if (!cue) return;
    const [from, to, duration, volume] = cue;
    const ctx = this.ctx, t = ctx.currentTime;
    const tone = ctx.createOscillator(), envelope = ctx.createGain();
    tone.type = key === "relay_click" ? "triangle" : "sine";
    tone.frequency.setValueAtTime(from, t).exponentialRampToValueAtTime(to, t + duration);
    envelope.gain.setValueAtTime(0, t).linearRampToValueAtTime(volume, t + .004)
      .exponentialRampToValueAtTime(.0001, t + duration);
    tone.connect(envelope).connect(this.bus);
    tone.start(t);
    tone.stop(t + duration);
  }

  async speak() {
    if (this.current || !this.queue.length) return;
    const ctx = this.ctx, id = this.queue.shift();
    const job = this.current = {id, abort: new AbortController()};
    const done = () => {
      if (job !== this.current) return;
      this.current = null;
      this.ambient.gain.setTargetAtTime(1, ctx.currentTime, .14);
      this.speak();
    };
    const text = this.state.lines[id];
    const rate = this.state.speed > 1 ? 1.16 : 1;
    this.ambient.gain.setTargetAtTime(.2, ctx.currentTime, .04);
    try {
      if (!this.buffers.has(text)) {
        const url = "/voice/" + encodeURIComponent(id) + ".wav";
        const response = await fetch(url, {signal: job.abort.signal, redirect: "error", cache: "no-store"});
        if (!response.ok) throw Error("Missing narration");
        const audio = await ctx.decodeAudioData(await response.arrayBuffer());
        if (job !== this.current) return;
        this.buffers.set(text, audio);
      }
      const source = job.source = ctx.createBufferSource();
      source.buffer = this.buffers.get(text);
      source.playbackRate.value = rate;
      source.connect(this.bus);
      source.onended = done;
      source.start();
    } catch {
      if (job !== this.current) return;
      const synth = window.speechSynthesis;
      const voice = synth?.getVoices().find(v => v.localService && /^en\b/i.test(v.lang));
      if (!voice) return done();
      const line = job.utterance = new SpeechSynthesisUtterance(text);
      Object.assign(line, {voice, rate, volume: .12, onend: done, onerror: done});
      synth.speak(line);
    }
  }

  directive({phase, active, positions, reserve, isolated, reduced, trim}) {
    // Board prompts are abbreviated on screen. Resume with their spoken IDs.
    return {
      IDLE: "D003", ORIENTATION: "D010",
      RESET: [null, "reset_start", "reset_reserve", "reset_isolate", "reset_trim", "reset_verify"][active],
      TRANSFER: reserve ? "D160" : "D110",
      ISOLATE: isolated ? "D160" : "D120",
      REGULATE: reduced || trim === 60 ? "D133" : "D130",
      VERIFY: positions[4] === "Up" ? "verify_held" : "D141",
      CHECK: "D142", WIN: "D200", FAIL: "D210",
    }[phase];
  }

  update(state) {
    const last = this.state;
    this.state = state;
    if (!this.ctx) return;
    if (state.generation !== last?.generation || state.paused || !state.connected) this.stop();
    if (state.paused || !state.connected) return;
    const opening = !this.output;
    if (opening) this.start();
    const now = this.ctx.currentTime;
    const base = 86 + state.power * .4;
    this.hum.frequency.setTargetAtTime(base, now, .15);
    this.rotor.frequency.setTargetAtTime(base + .25 + state.strain / 75, now, .15);
    this.level.gain.setTargetAtTime(state.phase === "FAIL" ? 0 : .012 + state.strain * .00017, now, .1);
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
      const result = this.queue.find(id => id === "D200" || id === "D210");
      this.queue = [result || this.queue.at(-1)];
    }
    this.speak();
  }
};
