// This module doubles as its own worker. Only the worker loads MediaPipe, and
// only after the visitor has turned on the camera and granted permission.
const VISION = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.35";
const MODEL = "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task";
const POSES = {Open_Palm: "palm", Closed_Fist: "fist", Pointing_Up: "point", Victory: "victory"};
const clamp = n => Math.max(0, Math.min(1, n));

function gesture(result) {
  const tip = result.landmarks[0]?.[8];
  if (!tip) return ["none", 0.5, 0.5];
  const top = result.gestures[0]?.[0];
  let kind = top?.score >= 0.5 ? POSES[top.categoryName] : undefined;

  // A pinch isn't one of the built-in poses. Compare the distance between
  // thumb and index tips to the size of this hand, excluding a curled fist.
  const hand = result.worldLandmarks[0];
  function distance(i, j) {
    const a = hand[i], b = hand[j];
    return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
  }
  // The classifier sometimes returns None for the back of a fist. A folded
  // fingertip is closer to the wrist than its middle joint.
  const folded = i => distance(0, i) < distance(0, i - 2);
  if (!kind && [8, 12, 16, 20].every(folded)) kind = "fist";
  if (kind !== "fist" && distance(4, 8) < 0.36 * distance(5, 17) && distance(0, 8) > distance(0, 5)) {
    kind = "pinch";
  }
  return [kind || "none", clamp(1 - tip.x), clamp(tip.y)];
}

async function listen() {
  const {FilesetResolver, GestureRecognizer} = await import(VISION + "/vision_bundle.mjs");
  const files = await FilesetResolver.forVisionTasks(VISION + "/wasm", true);
  // A real GPU answers a frame several times faster than the CPU, but a software one (no graphics driver for
  // the browser) is slower: time the first 8 frames on the GPU, and if they took over 45 ms the page starts this
  // worker again on the CPU (a second model in the same worker doesn't load).
  let delegate = self.location.hash === "#cpu" ? "CPU" : "GPU", times = delegate === "GPU" ? [] : null, model;
  const make = () => GestureRecognizer.createFromOptions(files, {
    baseOptions: {modelAssetPath: MODEL, delegate}, runningMode: "VIDEO", numHands: 1
  });
  try { model = await make(); } catch { delegate = "CPU"; times = null; model = await make(); }
  self.onmessage = ({data: frame}) => {
    try {
      const start = performance.now();
      self.postMessage(gesture(model.recognizeForVideo(frame, start)));
      if (times?.push(performance.now() - start) === 8) {
        if (times.sort((a, b) => a - b)[4] > 45) self.postMessage("slow");
        times = null;
      }
    } finally {
      frame.close();
    }
  };
  self.postMessage({delegate});
  self.postMessage("ready");
}

if (typeof document === "undefined") listen().catch(() => self.postMessage("error"));

export function handControls(video, onGesture, onStatus) {
  let current;
  function close(session, error) {
    if (!session || session !== current) return;
    current = null;
    clearTimeout(session.timer);
    session.worker?.terminate();
    session.stream?.getTracks().forEach(track => track.stop());
    video.srcObject = null;
    onGesture("none", 0.5, 0.5);
    onStatus(error ? "error" : "off", error || "Camera off.");
  }

  async function start() {
    if (current) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.Worker || !window.OffscreenCanvas || !window.createImageBitmap) {
      onStatus("error", "Camera controls unavailable here. Use the buttons to play.");
      return;
    }
    const session = current = {};
    onStatus("loading", "Waiting for camera access…");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {facingMode: "user", width: {ideal: 640}, height: {ideal: 480}, frameRate: {ideal: 30}}, audio: false
      });
      // A permission prompt can outlive Stop, even across another Start.
      if (current !== session) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      session.stream = stream;
      stream.getVideoTracks()[0].onended = () => close(session, "Camera disconnected. Try again or use the buttons.");
      const fail = () => close(session, "Hand tracking unavailable. Try again or use the buttons.");
      session.timer = setTimeout(fail, 45000);
      video.muted = video.playsInline = true;
      video.srcObject = stream;
      onStatus("loading", "Loading hand tracking…");
      await video.play();
      if (current !== session) return;

      function hire(hash) {
        const worker = session.worker = new Worker(import.meta.url + hash, {type: "module"});
        worker.onerror = worker.onmessageerror = fail;
        worker.onmessage = answer;
        return worker;
      }
      let lastFrame = -1;
      // At most one frame in flight. A slower phone skips frames instead of
      // responding to an old pose, and the tree can keep drawing throughout.
      // The next frame goes as soon as the camera has one: no wait in between.
      const next = () => video.requestVideoFrameCallback ? video.requestVideoFrameCallback(send) : (session.timer = setTimeout(send, 16));
      async function send() {
        if (current !== session) return;
        if (video.readyState < 2 || lastFrame === video.currentTime) return next();
        lastFrame = video.currentTime;
        try {
          const frame = await createImageBitmap(video);
          if (current !== session) return frame.close();
          session.worker.postMessage(frame, [frame]);
        } catch {
          fail();
        }
      }
      function answer({data}) {
        if (current !== session) return;
        if (data === "error") return fail();
        clearTimeout(session.timer);
        if (data === "slow") {   // the tree keeps its last pose while the CPU's model loads (it's cached by now)
          session.worker.terminate();
          hire("#cpu");
          return;
        }
        if (data?.delegate) return;
        if (data === "ready") { if (!session.ready) onStatus("active", "Show an open palm."); session.ready = true; }
        else onGesture(...data);
        send();
      }
      hire("");
    } catch (error) {
      close(session, error.name === "NotAllowedError"
        ? "Camera access blocked. Allow it in your browser or use the buttons."
        : "Camera unavailable. Try again or use the buttons.");
    }
  }
  return {start, stop: () => close(current)};
}
