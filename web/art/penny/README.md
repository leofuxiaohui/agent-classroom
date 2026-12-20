# Penny's avatar

Penny is a shaggy yellow puppet with a cobalt blue headset. The round face in `../penny.svg` and the
big smile in `wave.webp` use the same portrait. Keep the eyes aligned with the matching blink frame for
both `wave` and `bulb-wave`. The idle portrait `peek` shares the eyes and blink of `wave`.
For a new idle portrait, realign the two pupils in `.penny-eyes` and
the blink crop in `web/style.css`. The home page, chat button and chat header share those coordinates.
If the laptop or bulb moves, update its glow in the same file.

The avatar at the top of the chat (`web/widget.js`, styles in `web/style.css`) is one of fourteen poses. She floats
with no frame: each picture is cut out of its background (transparent around her), so the frosted header shows
through. Tap her and a card shows how she decided her last answer. Scroll down into a chat and she shrinks to
half size beside her pill, so the answers get the room; at the top of the chat she's full size again.

The poses come in two groups, `IDLE` and `WORKING` in `web/widget.js`, and the chat picks one to fit what's going on.

| Group | Pose | When |
|---|---|---|
| idle | `wave` | a brief reaction to a plain text answer |
| idle | `peek` | rests her paws and watches with a small smile from the first frame of each idle period |
| idle | `doze` | sleeps against a red clock after 20 seconds of idle time, until a tap on her, typing or a new request |
| idle | `glance` | while the mic listens, during a spoken reply or while she gets you a person |
| idle | `thumbs-up` | an answer that looked up your orders or returns |
| idle | `bulb-wave` | an answer from the help center (it blinks: `bulb-wave-blink.webp`, and the bulb glows) |
| idle | `celebrate` | an answer that changed your cart |
| idle | `star` | a brief reaction to a plain answer |
| working | `thinking` | the moment you send, and half the time it stays for anything that isn't an order or a how |
| working | `binoculars` | a second later, if you asked about an order, a delivery or a return |
| working | `reading` | a second later, if you asked how, why, or about care or a policy |
| working | `laptop` | a second later, half the time, for anything else (the screen glows) |
| working | `meditating` | after 9 seconds: she's still working |
| working | `wonder` | something went wrong |

While the loop runs the page can't see which tools she picks (the answer lists them afterwards), so the working
pose is a guess from your words. The pose after the answer comes from the tools and sources she really used.

A pose that says what she did (celebrate, thumbs-up, bulb-wave, binoculars, reading, meditating, wonder) always
means it. Where a pose says nothing, she varies it so the others get seen too: `NEUTRAL` in `web/widget.js` lists
them for a plain text answer (`done`), the guess for anything else (`working`) and a plain spoken answer (`rest`).

On the home page, chat button and open chat, `pennyIdle` in `web/faces.js` keeps Penny in `peek`
for 20 seconds before switching to `doze`. Her sleep has no timer. Closing the chat, focusing
the empty input and switching tabs all preserve that wait. Typing wakes her to read. A tap on her
wakes her with a hop and a fresh 20 seconds (`wake()`): on the home page, on her chat button (which
opens the chat with her awake), on the Agent page's Test pill and at the top of the open chat.
Starting a request or a voice chat also takes priority. With reduced motion the portrait changes
once at the deadline, without the blinks or small movements.

While she waits, `pennyGaze` in `web/faces.js` picks a direction and then brings her gaze back.
Her head follows a moment after her eyes. Tilts and little hops leave her breathing uninterrupted.
With reduced motion she keeps the original still eyes. A pose can also play a short video loop. The picture stays as the
fallback, so a missing or broken video never shows a blank space.

## Make a loop

1. Start from the full-size picture of the puppet in that pose.
2. In your AI video tool, use image-to-video with that picture as the first frame, and a prompt like the ones below.
3. Keep it to 3 to 5 seconds, square, at least 384 × 384, with a plain white background and the camera
   locked (no zoom, no pan). Ask for a seamless loop: the last frame should match the first.
4. Trim, square and shrink it (no sound, about 200 to 500 KB):

   ```bash
   ffmpeg -i raw.mp4 -vf "crop='min(iw,ih)':'min(iw,ih)',scale=384:384,fps=24" -t 4 -an -c:v libx264 -crf 28 -pix_fmt yuv420p -movflags +faststart web/art/penny/wave.mp4
   ```

   If it jumps where it loops, trim `-t` to the moment she's back where she started.
5. Name it after the pose (`wave.mp4`, `laptop.mp4`, ...), add the pose to `LOOPS` in `web/widget.js`, for
   example `const LOOPS = new Set(["wave"]);`, and run `uv run pytest -q tests/test_site.py -k penny`.
   The test fails if a file is in this folder but not used, or a pose has no picture.

A video can't be transparent, so it keeps its plain white background (#fff, like the top of the header), and
its edges fade into the header with a CSS mask. Keep her centred with some room around her: the pill covers the
bottom, and the mask softens the edges.

## Prompts to start from

- **wave:** The shaggy yellow puppet in a blue headset breathes gently, blinks once, and gives a small friendly
  nod, then returns to exactly the starting pose. Camera locked, plain white background, soft studio light.
  Seamless loop.
- **laptop:** Penny types happily at the laptop, head bobbing a little to the music in her blue
  headphones, while the laptop glows softly. Camera locked, plain white background. Seamless loop,
  ending on the starting pose.
- **bulb-wave:** The light bulb beside Penny's head flickers on brightly, her eyes light up and she gives a
  happy little bounce, then settles back into the starting pose. Camera locked, plain white background.
  Seamless loop.
