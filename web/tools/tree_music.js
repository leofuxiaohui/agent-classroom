// Gesture Tree's music: O Christmas Tree (O Tannenbaum, a folk carol, public domain) played on a music box made
// with WebAudio, so there's no sound file to load. tree.js imports it on the first press of Music. Or play your own
// song: it stays on this device, as a link to the file you picked.
const BEAT = 0.5;   // seconds a beat: a gentle waltz, three to a bar
const N = { C3: 130.81, F3: 174.61, G3: 196.0, A3: 220.0, Bb3: 233.08, C4: 261.63, E4: 329.63, F4: 349.23, G4: 392.0, A4: 440.0, Bb4: 466.16, C5: 523.25, D5: 587.33 };
// the tune in F: [note, beats]; each line is two bars' worth of phrase, and the bass follows the bars
const A = [["C4", 1], ["F4", .75], ["F4", .25], ["F4", 1.5], ["G4", .5], ["A4", .75], ["A4", .25], ["A4", 1.5], ["A4", .5],
  ["G4", .5], ["A4", .5], ["Bb4", 1], ["E4", 1], ["G4", 1], ["F4", 1]];
const B = [["C5", .5], ["C5", .5], ["A4", 1.5], ["D5", .5], ["C5", .5], ["C5", .5], ["Bb4", 1.5], ["Bb4", .5],
  ["Bb4", .5], ["Bb4", .5], ["G4", 1.5], ["C5", .5], ["Bb4", .5], ["Bb4", .5], ["A4", 1], ["C4", 1]];
const TUNE = [...A, ...A.slice(1), ["C4", 1], ...B, ...A.slice(1), ["C4", 1]];
// one chord a bar (root, then two chord notes): oom-pah-pah
const CHORDS = { F: ["F3", "A3", "C4"], C: ["C3", "G3", "Bb3"] };
const BARS = ["F", "F", "C", "F", "F", "F", "C", "F", "F", "C", "C", "F", "F", "F", "C", "F"];

export function create(volume = 0.6) {
  let ctx = null, master = null, timer = 0, at = 0, step = 0, beat = 0, playing = false, song = null, audio = null, vol = volume;
  const len = TUNE.reduce((s, [, b]) => s + b, 0);
  function pluck(freq, when, loud, long) {
    const o = ctx.createOscillator(), o2 = ctx.createOscillator(), g = ctx.createGain(), g2 = ctx.createGain();
    o.type = "sine"; o.frequency.value = freq; o2.type = "triangle"; o2.frequency.value = freq * 2; g2.gain.value = 0.18;
    g.gain.setValueAtTime(0.0001, when); g.gain.exponentialRampToValueAtTime(loud, when + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, when + long);
    o.connect(g); o2.connect(g2); g2.connect(g); g.connect(master);
    o.start(when); o2.start(when); o.stop(when + long + 0.05); o2.stop(when + long + 0.05);
  }
  function plan() {   // queue the next fifth of a second of notes, a little ahead, so the timing holds
    while (at < ctx.currentTime + 0.25) {
      const [name, beats] = TUNE[step];
      pluck(N[name], at, 0.32, Math.max(0.9, beats * BEAT * 1.6));
      // the bass on every beat that starts within this note
      const from = beat, to = beat + beats;
      for (let b = Math.ceil(from - 1e-6); b < to - 1e-6; b++) {
        const pickup = 1, bar = Math.floor((b - pickup) / 3), inBar = ((b - pickup) % 3 + 3) % 3;
        if (b < pickup) continue;
        const chord = CHORDS[BARS[bar % BARS.length]];
        pluck(N[chord[inBar]], at + (b - from) * BEAT, inBar ? 0.07 : 0.11, 0.7);
      }
      at += beats * BEAT; beat += beats; step++;
      if (step >= TUNE.length) { step = 0; beat = 0; at += BEAT; }   // a breath, then round again
    }
  }
  function carol() {
    ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
    if (!master) { master = ctx.createGain(); master.connect(ctx.destination); }
    master.gain.value = vol; ctx.resume();
    step = 0; beat = 0; at = ctx.currentTime + 0.08; plan(); timer = setInterval(plan, 60);
  }
  function hush() {
    clearInterval(timer); timer = 0;
    if (master) { const m = master; m.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.08); master = null; setTimeout(() => m.disconnect(), 400); }
    if (audio) audio.pause();
  }
  return {
    get playing() { return playing; },
    get song() { return !!song; },
    length: len,
    play() { hush(); playing = true; if (song) { audio.volume = vol; audio.play().catch(() => {}); } else carol(); },
    stop() { playing = false; hush(); },
    volume(v) { vol = v; if (master) master.gain.setTargetAtTime(v, ctx.currentTime, 0.05); if (audio) audio.volume = v; },
    useFile(file) {
      hush(); if (song) URL.revokeObjectURL(song);
      song = URL.createObjectURL(file); audio = audio || new Audio(); audio.loop = true; audio.src = song;
    },
    useCarol() { if (audio) { audio.pause(); audio.removeAttribute("src"); } if (song) URL.revokeObjectURL(song); song = null; },
  };
}
