// The music box as a small band: the tune on one instrument, soft piano broken chords under it, a warm string pad,
// all in a hall, with a human touch (a little give in time and loudness, a slowing last bar). Instruments are either
// recorded notes (FluidR3 GM by Frank Wen, CC BY 3.0) pitched to the nearest note, or made in code ("synth").
import {bars} from "./starlight-music.js";

const STEP = {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11};
export const NOTE_NAMES = ["C", "D", "E", "Gb", "Ab", "Bb"];   // every other semitone: each note is at most one away
export const LEADS = {
  music_box: {label: "Music box", shift: 12, level: .9, ring: 2.6},
  celesta: {label: "Celesta", shift: 12, level: .95, ring: 1.8},
  acoustic_grand_piano: {label: "Piano", shift: 0, level: .8, ring: 1.2},
  glockenspiel: {label: "Orchestra bells", shift: 12, level: .55, ring: 2.2},
};
export const RANGES = {music_box: [4, 6], celesta: [4, 6], glockenspiel: [5, 6], acoustic_grand_piano: [2, 5], string_ensemble_1: [3, 4]};
const midi = name => 12 * (Number(name.at(-1)) + 1) + STEP[name[0]] + (name[1] === "b" ? -1 : 0);

// Fetch and decode one instrument's notes: a Map from MIDI pitch to its AudioBuffer.
export async function notes(ctx, base, instrument) {
  const [lo, hi] = RANGES[instrument], out = new Map();
  const names = [];
  for (let o = lo; o <= hi; o++) for (const n of NOTE_NAMES) names.push(n + o);
  await Promise.all(names.map(async name => {
    const r = await fetch(`${base}/${instrument}/${name}.mp3`);
    if (r.ok) out.set(midi(name), await ctx.decodeAudioData(await r.arrayBuffer()));
  }));
  return out;
}

// A hall: a stereo tail of decaying noise, mixed under the dry sound.
export function hall(ctx, seconds = 2.6, wet = .3) {
  const rate = ctx.sampleRate, ir = ctx.createBuffer(2, rate * seconds, rate);
  let seed = 7;
  const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
  for (let c = 0; c < 2; c++) {
    const d = ir.getChannelData(c);
    for (let i = 0; i < d.length; i++) d[i] = rand() * Math.exp(-i / rate / (seconds / 5.5)) * (i < rate * .012 ? 0 : 1);
  }
  const input = ctx.createGain(), output = ctx.createGain(), verb = ctx.createConvolver(), dry = ctx.createGain(), wetGain = ctx.createGain();
  verb.buffer = ir; dry.gain.value = 1; wetGain.gain.value = wet;
  input.connect(dry).connect(output);
  input.connect(verb).connect(wetGain).connect(output);
  return {input, output};
}

function sampled(ctx, out, kit, note, time, length, level, ring, pan = 0) {
  let best, far = Infinity;
  for (const k of kit.keys()) if (Math.abs(k - note) < far) { far = Math.abs(k - note); best = k; }
  if (best === undefined) return;
  const src = ctx.createBufferSource(), env = ctx.createGain(), p = ctx.createStereoPanner();
  src.buffer = kit.get(best);
  src.playbackRate.value = 2 ** ((note - best) / 12);
  const end = time + Math.max(length, ring);
  env.gain.setValueAtTime(level, time);
  env.gain.setTargetAtTime(0, end, .18);
  p.pan.value = pan;
  src.connect(env).connect(p).connect(out);
  src.start(time);
  src.stop(end + 1.2);
}

// Made in code: a bell from two sine waves (one bending the other, which gives the metal its shimmer), a soft
// electric-piano chord, and a pad of slightly detuned saws through a low-pass filter.
function bell(ctx, out, note, time, length, level) {
  const hz = 440 * 2 ** ((note - 69) / 12), car = ctx.createOscillator(), mod = ctx.createOscillator();
  const depth = ctx.createGain(), env = ctx.createGain();
  car.frequency.value = hz; mod.frequency.value = hz * 3.5;
  depth.gain.setValueAtTime(hz * 2.2, time); depth.gain.exponentialRampToValueAtTime(hz * .05, time + 1.2);
  env.gain.setValueAtTime(0, time); env.gain.linearRampToValueAtTime(level * .5, time + .004);
  env.gain.exponentialRampToValueAtTime(.0001, time + 2.4);
  mod.connect(depth).connect(car.frequency); car.connect(env).connect(out);
  for (const o of [car, mod]) { o.start(time); o.stop(time + 2.5); }
}
function keys(ctx, out, note, time, length, level) {
  const hz = 440 * 2 ** ((note - 69) / 12), env = ctx.createGain(), lp = ctx.createBiquadFilter();
  lp.frequency.value = 1800;
  env.gain.setValueAtTime(0, time); env.gain.linearRampToValueAtTime(level * .45, time + .006);
  env.gain.setTargetAtTime(0, time + .02, .5);
  for (const [type, ratio, g] of [["triangle", 1, 1], ["sine", 2, .25]]) {
    const o = ctx.createOscillator(), og = ctx.createGain();
    o.type = type; o.frequency.value = hz * ratio; og.gain.value = g;
    o.connect(og).connect(env); o.start(time); o.stop(time + 3);
  }
  env.connect(lp).connect(out);
}
function pad(ctx, out, notesOn, time, length, level) {
  const lp = ctx.createBiquadFilter(), env = ctx.createGain();
  lp.frequency.value = 900; lp.Q.value = .3;
  env.gain.setValueAtTime(0, time); env.gain.linearRampToValueAtTime(level * .07, time + .35);
  env.gain.setTargetAtTime(0, time + length, .4);
  for (const n of notesOn) for (const cents of [-7, 7]) {
    const o = ctx.createOscillator();
    o.type = "sawtooth"; o.frequency.value = 440 * 2 ** ((n - 69) / 12); o.detune.value = cents;
    o.connect(lp); o.start(time); o.stop(time + length + 2);
  }
  lp.connect(env).connect(out);
}

// Play one song from `start`; returns when it ends. kit: {lead, leadName, piano, strings} of Maps, or {synth: true}.
export function perform(ctx, out, song, start, kit, gentle = 1) {
  const beat = 60 / song.bpm, tune = bars(song), lead = LEADS[kit.leadName] || {shift: 0, level: .8, ring: 1};
  let seed = 11;
  const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  let t = start;
  tune.forEach((bar, i) => {
    const last = i === tune.length - 1, stretch = last ? 1.35 : 1, b = beat * stretch;
    const {chord, length, notes: tuneNotes} = bar;
    if (chord) {
      const [root, ...upper] = chord, tones = [root + 12, ...upper];
      // broken chords in eighths: the root on the beat, then the chord's notes rising and falling
      const flow = [root, tones[1], tones[2] ?? tones[1], tones[1]];
      for (let e = 0; e < length * 2; e++) {
        const note = e === 0 ? root : flow[1 + (e - 1) % 3];
        const when = t + e * b / 2 + (rand() - .5) * .012, level = (e === 0 ? .34 : .2) * (.85 + .3 * rand()) * gentle;
        if (kit.synth) keys(ctx, out, note, when, b / 2, level);
        else sampled(ctx, out, kit.piano, note, when, b / 2, level * .9, .9, -.25);
      }
      if (kit.synth) pad(ctx, out, [root + 12, ...upper], t, length * b, .9 * gentle);
      else for (const n of [root + 12, ...upper.map(u => u - 12)]) sampled(ctx, out, kit.strings, n, t + .02, length * b, .09 * gentle, length * b, .3);
    }
    for (const [note, at, len] of tuneNotes) {
      if (!note) continue;
      const when = t + at * b + (rand() - .5) * .016 + (at % 1 ? .006 : 0);
      const level = (at === 0 ? 1 : .86) * (.9 + .15 * rand());
      if (kit.synth) bell(ctx, out, note + 12, when, len * b, level * .5);
      else sampled(ctx, out, kit.lead, note + lead.shift, when, len * b, level * lead.level * .55, lead.ring, .1);
    }
    t += length * b;
  });
  return t + 2.5;
}
