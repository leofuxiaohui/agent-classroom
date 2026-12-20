// Six carols everyone knows, all public domain, played by the music box: the tune on bells, with the bar's chord
// under it (its root on the first beat, then its notes one a beat). Each bar is "chord note length note length ...",
// a length in quarter notes; "-" is a bar without a chord (a pickup), R a rest.
export const SONGS = [
  {name: "Jingle Bells", bpm: 168, tune: `G B4 1 B4 1 B4 2 | G B4 1 B4 1 B4 2 | G B4 1 D5 1 G4 1.5 A4 .5 | G B4 4 |
    C C5 1 C5 1 C5 1.5 C5 .5 | G C5 1 B4 1 B4 1 B4 .5 B4 .5 | A7 B4 1 A4 1 A4 1 B4 1 | D7 A4 2 D5 2 |
    G B4 1 B4 1 B4 2 | G B4 1 B4 1 B4 2 | G B4 1 D5 1 G4 1.5 A4 .5 | G B4 4 |
    C C5 1 C5 1 C5 1.5 C5 .5 | G C5 1 B4 1 B4 1 B4 .5 B4 .5 | D7 D5 1 D5 1 C5 1 A4 1 | G G4 4`},
  {name: "We Wish You a Merry Christmas", bpm: 156, tune: `- D4 1 | G G4 1 G4 .5 A4 .5 G4 .5 F#4 .5 | C E4 1 E4 1 E4 1 |
    A7 A4 1 A4 .5 B4 .5 A4 .5 G4 .5 | D F#4 1 D4 1 D4 1 | B7 B4 1 B4 .5 C5 .5 B4 .5 A4 .5 | Em G4 1 E4 1 D4 .5 D4 .5 |
    D7 E4 1 A4 1 F#4 1 | G G4 3 | G G4 1 G4 1 G4 1 | D F#4 2 F#4 1 | Em G4 1 F#4 1 E4 1 | D D4 2 A4 1 |
    G B4 1 A4 .5 A4 .5 G4 1 | D D5 1 D4 1 D4 .5 D4 .5 | D7 E4 1 A4 1 F#4 1 | G G4 3`},
  {name: "Deck the Halls", bpm: 144, tune: `G D5 1.5 C5 .5 B4 1 A4 1 | G G4 1 A4 1 B4 1 G4 1 | D7 A4 .5 B4 .5 C5 .5 A4 .5 B4 1.5 A4 .5 |
    G G4 1 F#4 1 G4 2 | G D5 1.5 C5 .5 B4 1 A4 1 | G G4 1 A4 1 B4 1 G4 1 | D7 A4 .5 B4 .5 C5 .5 A4 .5 B4 1.5 A4 .5 |
    G G4 1 F#4 1 G4 2 | D A4 1.5 B4 .5 C5 1 A4 1 | G B4 1.5 C5 .5 D5 1 A4 1 | A7 B4 .5 C#5 .5 D5 1 E5 .5 F#5 .5 G5 1 |
    D F#5 1 E5 1 D5 2 | G D5 1.5 C5 .5 B4 1 A4 1 | G G4 1 A4 1 B4 1 G4 1 | C E5 .5 E5 .5 E5 .5 E5 .5 D5 1.5 C5 .5 |
    G B4 1 A4 1 G4 2`},
  {name: "O Christmas Tree", bpm: 92, tune: `- D4 1 | G G4 .75 G4 .25 G4 1 A4 1 | G B4 .75 B4 .25 B4 1.5 B4 .5 |
    D7 A4 .5 B4 .5 C5 1 F#4 1 | G A4 1 G4 1 D4 1 | G G4 .75 G4 .25 G4 1 A4 1 | G B4 .75 B4 .25 B4 1.5 B4 .5 |
    D7 A4 .5 B4 .5 C5 1 F#4 1 | G A4 1 G4 1 R .5 D5 .5 | G D5 .5 B4 .5 E5 1.5 D5 .5 | Am D5 .5 C5 .5 C5 1.5 C5 .5 |
    D7 C5 .5 A4 .5 D5 1.5 C5 .5 | G C5 .5 B4 .5 B4 1 D4 1 | G G4 .75 G4 .25 G4 1 A4 1 | G B4 .75 B4 .25 B4 1.5 B4 .5 |
    D7 A4 .5 B4 .5 C5 1 F#4 1 | G A4 1 G4 2`},
  {name: "Silent Night", bpm: 72, tune: `C G4 1.5 A4 .5 G4 1 | C E4 3 | C G4 1.5 A4 .5 G4 1 | C E4 3 | G D5 2 D5 1 | G B4 3 |
    C C5 2 C5 1 | C G4 3 | F A4 2 A4 1 | F C5 1.5 B4 .5 A4 1 | C G4 1.5 A4 .5 G4 1 | C E4 3 | F A4 2 A4 1 |
    F C5 1.5 B4 .5 A4 1 | C G4 1.5 A4 .5 G4 1 | C E4 3 | G D5 2 D5 1 | G7 F5 1.5 D5 .5 B4 1 | C C5 3 | C E5 3 |
    C C5 1.5 G4 .5 E4 1 | G7 G4 1.5 F4 .5 D4 1 | C C4 3 | C C4 3`},
  {name: "Joy to the World", bpm: 116, tune: `D D5 2 C#5 1.5 B4 .5 | G A4 3 G4 1 | D F#4 2 E4 2 | A7 D4 3 A4 1 | G B4 3 B4 1 |
    A C#5 3 C#5 1 | D D5 3 D5 1 | D D5 1 C#5 1 B4 1 A4 1 | D A4 1.5 G4 .5 F#4 1 D5 1 | D D5 1 C#5 1 B4 1 A4 1 |
    D A4 1.5 G4 .5 F#4 1 F#4 1 | D F#4 1 F#4 1 F#4 1 F#4 .5 G4 .5 | D A4 3 G4 .5 F#4 .5 | A7 E4 1 E4 1 E4 1 E4 .5 F#4 .5 |
    A G4 3 F#4 .5 E4 .5 | D D4 1 D5 2 B4 1 | D A4 1.5 G4 .5 F#4 1 G4 1 | A7 F#4 2 E4 2 | D D4 4`},
];
const STEP = {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11};
const pitch = name => 12 * (Number(name.at(-1)) + 1) + STEP[name[0]] + (name[1] === "#" ? 1 : name[1] === "b" ? -1 : 0);
function chord(name) {
  if (name === "-") return null;
  const [, root, kind] = name.match(/^([A-G][#b]?)(m|7)?$/);
  const bass = pitch(root + "3");
  return [bass, ...(kind === "m" ? [3, 7] : kind === "7" ? [4, 10] : [4, 7]).map(n => bass + 12 + n)];
}
// Each song as bars of {chord, length, notes: [[pitch or 0, start, length]]}, read once.
export function bars(song) {
  return song.tune.split("|").map(bar => {
    const [name, ...rest] = bar.trim().split(/\s+/);
    const notes = [];
    let at = 0;
    for (let i = 0; i < rest.length; i += 2) {
      const length = Number(rest[i + 1]);
      notes.push([rest[i] === "R" ? 0 : pitch(rest[i]), at, length]);
      at += length;
    }
    return {chord: chord(name), length: at, notes};
  });
}

// onSong(name) says which carol is playing. choice: -1 plays the carols one after another, else that one again.
export function music(onChange, onSong = () => {}) {
  let ctx, master, track, timer;
  let playing = false, volume = .4, bar = 0, next = 0, attempt = 0, choice = -1, song = 0, tune = bars(SONGS[0]);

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
    const beat = 60 / SONGS[song].bpm;
    next = Math.max(next, ctx.currentTime + .02);
    if (bar === 0) onSong(SONGS[song].name);
    const {chord, length, notes} = tune[bar];
    if (chord) for (let b = 0; b < length; b++) bell(b ? chord[1 + (b - 1) % (chord.length - 1)] : chord[0], next + b * beat, b ? .075 : .12);
    for (const [note, at] of notes) if (note) bell(note, next + at * beat, .17);
    next += length * beat;
    if (++bar === tune.length) {   // the end of the song: a breath, then the next carol (or this one again)
      bar = 0;
      next += 2 * beat;
      if (choice < 0) song = (song + 1) % SONGS.length;
      tune = bars(SONGS[song]);
    }
    timer = setTimeout(schedule, (next - ctx.currentTime - .5) * 1000);
  }

  function choose(i) {   // -1: all the carols in turn
    choice = i;
    song = i < 0 ? 0 : i;
    tune = bars(SONGS[song]);
    bar = 0;
    if (playing && !track) {
      clearTimeout(timer);
      next = ctx.currentTime + .15;
      schedule();
    }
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
    song = Math.max(choice, 0);
    tune = bars(SONGS[song]);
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

  return {toggle: () => playing ? pause() : play(), pause: () => pause(), setVolume, setFile, chime, choose};
}
