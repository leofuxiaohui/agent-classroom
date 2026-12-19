// Gesture Tree's hand: tree.js imports this file only when you press Use my hand. It opens the camera and loads
// MediaPipe's gesture recognizer (its code from jsDelivr, its 8 MB model from Google's storage; both too big to serve
// from here), then calls onFrame for every video frame with the pose it is sure of. The video stays on this device.
const LIB = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.5.0";
const MODEL = "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task";
const SURE = 0.55, STEADY = 4;   // a pose counts once it scores 0.55 and holds for four frames running

async function recognizer() {
  const vision = await import(`${LIB}/vision_bundle.mjs`);
  const files = await vision.FilesetResolver.forVisionTasks(`${LIB}/wasm`);
  const make = delegate => vision.GestureRecognizer.createFromOptions(files, {
    baseOptions: { modelAssetPath: MODEL, delegate }, runningMode: "VIDEO", numHands: 1,
  });
  try { return await make("GPU"); } catch { return make("CPU"); }
}

export async function start({ video, onFrame }) {
  const camera = navigator.mediaDevices?.getUserMedia({ audio: false, video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } } });
  if (!camera) throw Object.assign(new Error("no camera"), { name: "NotFoundError" });
  const [stream, rec] = await Promise.allSettled([camera, recognizer()]).then(([s, r]) => {
    if (s.status === "rejected") { r.value && r.value.close(); throw s.reason; }
    if (r.status === "rejected") { s.value.getTracks().forEach(t => t.stop()); throw r.reason; }
    return [s.value, r.value];
  });
  video.srcObject = stream; await video.play();
  let run = true, raf = 0, seen = -1, maybe = "", held = 0, sure = "";
  const loop = () => {
    if (!run) return;
    raf = requestAnimationFrame(loop);
    if (video.readyState < 2 || video.currentTime === seen) return;
    seen = video.currentTime;
    const r = rec.recognizeForVideo(video, performance.now());
    const lm = r.landmarks && r.landmarks[0], top = r.gestures && r.gestures[0] && r.gestures[0][0];
    const name = lm ? (top && top.score >= SURE ? top.categoryName : "None") : "";
    if (name === maybe) held++; else { maybe = name; held = 1; }
    if (held >= STEADY) sure = name;
    // the picture is mirrored, so x is flipped: move your hand right and the dot goes right
    const tip = lm ? lm[8] : null, palm = lm ? lm[9] : null;
    onFrame({ gesture: sure, hand: !!lm, x: tip ? 1 - tip.x : 0.5, y: tip ? tip.y : 0.5, cx: palm ? 1 - palm.x : 0.5 });
  };
  loop();
  return {
    stop() {
      run = false; cancelAnimationFrame(raf);
      stream.getTracks().forEach(t => t.stop()); video.srcObject = null; rec.close();
    },
  };
}
