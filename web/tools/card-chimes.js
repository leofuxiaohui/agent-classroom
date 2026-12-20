function makeChimes() {
  // Notes are semitones from middle C. All of the gestures share one little pentatonic music box.
  const cues = {
    hello: [[16,19,24], .078, .86, .55],
    open: [[7,12,16,19,26,24], .115, 1.45, .66],
    close: [[16,12], .095, .56, .38],
    star: [[24,28,31,36], .061, 1.12, .4],
    gift: [[9,16,21,24], .093, 1.08, .62],
    snow: [[33,28,26,19], .132, 1.24, .26],
    lights: [[19,24,28], .065, .85, .44]
  };
  let audio = null, master, noise, pick = 0, last = -1, lastTurn = -1;
  const enabled = () => !!audio && audio.state !== "closed";

  function bell(t, step, duration, strength) {
    const pitch = 261.626 * Math.pow(2, step / 12);
    // A soft strike, a gently beating pair of tines and two quicker, slightly stretched overtones.
    for (const [ratio, level, ring] of [[1,.78,1],[1.003,.22,.92],[2.014,.19,.42],[3.98,.055,.21]]) {
      const osc = audio.createOscillator(), amp = audio.createGain();
      const end = t + duration * ring;
      osc.frequency.value = pitch * ratio;
      amp.gain.setValueAtTime(0,t);
      amp.gain.linearRampToValueAtTime(strength * level,t + .006);
      amp.gain.exponentialRampToValueAtTime(.0001,end);
      osc.connect(amp).connect(master);
      osc.start(t);
      osc.stop(end);
    }
  }

  function rustle(t, length, level) {
    const paper = audio.createBufferSource(), band = audio.createBiquadFilter(), amp = audio.createGain();
    paper.buffer = noise;
    band.type = "bandpass";
    band.Q.value = .86;
    band.frequency.setValueAtTime(3100,t);
    band.frequency.exponentialRampToValueAtTime(790,t + length);
    // Two overlapping creases in a sheet of paper.
    for (const [when, gain] of [[0,0],[.12,.7],[.22,.16],[.54,1],[.7,.23],[.8,.35],[1,0]]) {
      amp.gain.linearRampToValueAtTime(level * gain,t + when * length);
    }
    paper.connect(band).connect(amp).connect(master);
    paper.start(t, Math.random() * .12, length);
  }

  function play(name) {
    if (!enabled()) return;
    const ctx = audio;
    try {
      if (ctx.state !== "running") ctx.resume().catch(() => { if (audio === ctx) set(false); });
      const t = ctx.currentTime + .01;
      if (name === "turn") {
        if (t - lastTurn > .16) rustle(t,.105,.19);
        lastTurn = t;
        return;
      }
      if (t - last < .072) return;
      last = t;
      if (name === "open" || name === "close") rustle(t,name === "open" ? .47 : .32,.43);
      if (name === "pick") return bell(t,[16,19,21,24,19][pick++ % 5],.41,.36);
      if (!Object.hasOwn(cues,name)) return;
      const [notes, interval, length, level] = cues[name];
      notes.forEach((step,i) => bell(t + i * interval + (name === "open" ? .115 : 0),
        step, length, level * (1 - i * .055)));
    } catch { set(false); }
  }

  function set(on) {
    if (!on) {
      const old = audio;
      audio = null;
      if (old && old.state !== "closed") {
        try { master.gain.setTargetAtTime(0,old.currentTime,.005); } catch {}
        setTimeout(() => old.close().catch(() => {}),35);
      }
      return false;
    }
    if (enabled()) return true;
    try {
      // Create the audio engine only inside the opt-in tap.
      const Context = window.AudioContext || window.webkitAudioContext;
      if (!Context) return false;
      audio = new Context();
      master = audio.createGain();
      master.gain.value = .115;
      master.connect(audio.destination);
      noise = audio.createBuffer(1,Math.ceil(audio.sampleRate * .6),audio.sampleRate);
      const data = noise.getChannelData(0);
      for (let i=0;i<data.length;i++) data[i] = Math.random() * 2 - 1;
      last = lastTurn = -1;
      play("hello");
    } catch { set(false); }
    return enabled();
  }

  return { set, play, enabled };
}
