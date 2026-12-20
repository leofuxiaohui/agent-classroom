// A little waltz in D. Each bar starts with the three accompaniment beats,
// then the melody in eighth notes (MIDI pitches, with 0 for a rest).
const bars = [
  [50, 57, 66,  78, 0, 81, 0, 76, 78],
  [49, 57, 64,  76, 0,  0,73, 69,  0],
  [47, 54, 62,  74, 0, 78, 0, 81, 78],
  [45, 54, 61,  76, 0,  0, 0, 73, 74],
  [43, 55, 59,  79, 0, 83, 0, 78, 79],
  [42, 57, 62,  78, 0,  0,74, 69,  0],
  [40, 55, 62,  71, 0, 74,76, 79,  0],
  [45, 55, 61,  76, 0,  0, 0, 81, 80],
  [47, 54, 62,  81, 0, 86, 0, 85, 81],
  [43, 55, 62,  83, 0,  0,79, 74,  0],
  [50, 57, 66,  78, 0, 81, 0, 76, 78],
  [45, 57, 61,  76, 0,  0, 0, 73, 74],
  [43, 55, 59,  79, 0, 83,81, 79,  0],
  [45, 55, 61,  76, 0, 73, 0, 69, 76],
  [50, 57, 66,  74, 0,  0, 0,  0,  0],
  [50, 59, 64,   0, 0,  0,69, 74, 76],
];

export function music(onChange) {
  let ctx, master, track, timer;
  let playing = false, volume = .4, bar = 0, next = 0, attempt = 0;

  function bell(note, time, level) {
    const hz = 440 * 2 ** ((note - 69) / 12);
    // A soft fundamental and two shorter, slightly inharmonic overtones.
    for (const [ratio, strength, seconds] of [[1, 1, 2.3], [2.01, .17, .8], [5.4, .055, .33]]) {
      const osc = ctx.createOscillator(), envelope = ctx.createGain();
      osc.frequency.value = hz * ratio;
      envelope.gain.setValueAtTime(0, time);
      envelope.gain.linearRampToValueAtTime(level * strength, time + .008);
      envelope.gain.exponentialRampToValueAtTime(.00001, time + seconds);
      osc.connect(envelope).connect(master);
      osc.start(time);
      osc.stop(time + seconds);
    }
  }

  // Schedule on the audio clock so rendering or hand tracking won't change the tempo.
  function schedule() {
    const beat = 60 / 102;
    next = Math.max(next, ctx.currentTime + .02);
    const [bass, mid, high, ...melody] = bars[bar];
    bell(bass, next, .13);
    bell(mid, next + beat, .085);
    bell(high, next + 2 * beat, .07);
    melody.forEach((note, i) => { if (note) bell(note, next + i * beat / 2, .17); });
    next += 3 * beat;
    bar = (bar + 1) % bars.length;
    timer = setTimeout(schedule, (next - ctx.currentTime - .5) * 1000);
  }

  function pause(message = "") {
    attempt++;
    playing = false;
    clearTimeout(timer);
    track?.pause();
    ctx?.suspend();
    onChange(false, message);
  }

  async function play() {
    const id = ++attempt;
    try {
      ctx ||= new (window.AudioContext || window.webkitAudioContext)();
      if (!master) {
        master = ctx.createGain();
        master.gain.value = volume;
        master.connect(ctx.destination);
        if (track) ctx.createMediaElementSource(track).connect(master);
      }
      playing = true;
      onChange(true, "");
      await Promise.all([ctx.resume(), track?.play()]);
      if (id === attempt && !track) schedule();
    } catch {
      if (id === attempt) pause(track ? "Try another song or use the music box." : "Music is unavailable in this browser.");
    }
  }

  function setFile(file) {
    const resume = playing;
    pause();
    master?.disconnect();
    master = null;
    bar = next = 0;
    if (track) {
      track.onerror = null;
      URL.revokeObjectURL(track.src);
      track = null;
    }
    if (file) {
      track = new Audio();
      track.loop = true;
      track.onerror = () => pause("Try another song or use the music box.");
      track.src = URL.createObjectURL(file);
    }
    if (resume) play();
  }

  function setVolume(value) {
    volume = Math.max(0, Math.min(1, Number(value)));
    if (master) master.gain.setTargetAtTime(volume, ctx.currentTime, .02);
  }

  function chime() {
    if (playing) [81, 86, 90].forEach((note, i) => bell(note, ctx.currentTime + i * .09, .12));
  }

  return {toggle: () => playing ? pause() : play(), pause: () => pause(), setVolume, setFile, chime};
}
