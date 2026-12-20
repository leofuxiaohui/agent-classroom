# Gesture Tree: spec

A free holiday toy on the Art page at `/art/gesture-tree`: a 3D Christmas tree made of glowing points that you
steer with your hand in front of the camera, or with a mouse or a finger. Open your hand and the tree bursts into a
cloud of stars; close it and the stars fly back into a tree. Point at a gift to open it and a photo pops out.

It has nothing to do with agents (the owner, 2026-12-19: "Pure holiday toy"). It is built from the owner's screen
recording of a gesture tree post, in our own art and words; the idea is a common one (many open versions on GitHub),
and no one's code, art or prompt is copied.

## The owner's answers (2026-12-19)

| Question | Answer |
|---|---|
| Tie to the course? | No: a pure holiday toy, like the Christmas card maker |
| Where on /tools? | Its own card in the grid, with its own print and share picture |
| Photos in the gifts | AI prints, with no "Made with AI" label |
| Season | Christmas until 6 January, then a winter tree that stays all year |

A second tree, the Starlight Tree, was built in another session at the same time, and sits beside this one on the Art
page at `/art/starlight-tree`. Each keeps to its own files and its own path, so the two never edit each other's code.

## What you see

- A night stage that fills the window under the site's top bar. On it, a cone of about 8,000 glowing points (4,000 on a
  phone): green, with a gold spiral of lights wound up it, a few red and white baubles, and a small gold star on top
  that turns slowly and glows softly (no flicker). Snow falls in front and behind. The tree turns slowly on its own.
- Six gift boxes hang from the branches on thin gold strings: red, green, gold and teal, each with a gold ribbon and a bow.
- At the top, **Merry Christmas** in a script face, cream fading to warm gold, with a soft glow.
- A bar along the bottom: **Use my hand**, **Scatter** (it reads **Gather** while the stars are out), **Music**, and
  **⋯** for the settings.
- Under the stage, like every tool: the title row with the Share pill, a short "How to play" list, and "Questions people ask".

## How you play

| With your hand (camera on) | With a mouse or a finger | It does |
|---|---|---|
| Open hand | Scatter | The tree bursts into a slow cloud of stars |
| Fist | Gather | The stars fly back into the tree |
| Point one finger | Move the pointer | A gold dot follows your fingertip; hold it on a gift 0.8 s to open it |
| Two fingers (a V), move left or right | Drag | The tree turns that way, faster the farther you move |
| Thumb up | Music | Music on or off |
| | Scroll or pinch | Zoom in and out |
| | Click or tap a gift | Opens it |

- A pose counts only after it holds for 4 frames in a row, so a hand passing by does nothing.
- While the camera is on, a small mirror view sits in a corner with the pose it sees ("Open hand").
- Keyboard: the arrow keys turn the tree, S scatters, G gathers, M plays music, and Tab reaches each gift (a real
  button, named "Gift 3 of 6"); Enter opens it.

## The gifts

- Opening a gift: its lid lifts, and a polaroid rises out of it to the middle of the screen, with a short caption
  written by hand. Close it with ✕, Esc, a tap outside, or a fist.
- The six photos are drawings made with an image model, in the blog's print style: an engraving on cream
  paper, tinted green and gold. They show cozy winter scenes with no store things in them: a mug by a frosty window,
  a gingerbread house, a sled in the snow, a wreath on a door, a fireplace with stockings, and a snowy cabin at night.
  They carry no "Made with AI" label (the owner's call).
- **Use my photo** on an open polaroid swaps in your own. The photo is shrunk in the browser and kept only there
  (localStorage), so it's still there next time; **Put back** restores the drawing. Nothing is uploaded.

## Music

- Built in: *O Christmas Tree* (O Tannenbaum, a carol in the public domain), played as a soft music-box waltz by the
  Web Audio API, so there's no sound file to load. Off until you press Music; never on by itself.
- **Your own song** in the settings plays an mp3 or wav file from your device. It stays in the browser.
- A volume slider sits in the settings.

## Settings (⋯)

- Colors: **Classic** (green and gold), **Frost** (silver and ice blue), **Rose** (pink and gold).
- How many lights: a slider, 2,000 to 12,000.
- Snow on or off, and how fast the tree turns.
- The settings are kept in this browser.

## The seasons

- 1 December to 6 January: the Christmas tree as above.
- From 7 January: the same tree under **Let it snow**, with glass baubles in place of the gift boxes. The baubles open
  the same six photos. The page's title and card stay the same all year: "Gesture Tree".
- `?season=winter` and `?season=christmas` force a season for testing.

## Privacy, speed and the camera

- The camera is off until you press **Use my hand**. Then the browser asks for permission. The video never leaves
  the device: each frame is read in the page and thrown away.
- MediaPipe's gesture model (8.4 MB) and its engine (13.8 MB) load from MediaPipe's own servers (jsDelivr and Google)
  only after that press, and the page says so next to the button. They're too big to serve from this site: on
  Vercel, `/static` goes through the Python function, which can send at most 4.5 MB per response.
- three.js (MIT) is served from this site, in `web/tools/vendor/`, so opening the page calls no other site.
- The site's header denies the camera everywhere; this page alone allows it for itself (`camera=(self)`).
- No camera, or permission refused: the mouse and touch controls still work, and a line says why the hand is off.
- Less motion: the tree doesn't turn by itself, snow stands still, and scatter and gather jump to the end.
- Speed: the points are one draw call with an additive glow sprite (no post-processing pass). The page drops to
  fewer points when a frame takes too long, and stops drawing while the tab is hidden.

## Files

- `workshop/gesture_tree.py`: the route, title, description, FAQ, structured data and the Markdown copy.
- `web/tools/tree.html`, `tree.css`, `tree.js` (the scene and controls), `tree-hands.js` (the camera and poses),
  `tree-music.js` (the carol and your own song).
- `web/tools/tree/`: the six photos (`gift-1.webp` to `gift-6.webp`).
- `web/art/art-tree.webp` (its card on the Art page), `art-tree-thumb.webp` (the menus) and `art-tree-og.jpg` (its
  shared link): screenshots of the tree itself.
- Its card is in `PIECES` in `workshop/art.py`; its old address, `/tools/gesture-tree`, redirects here.

## Done when

- `tests/test_gesture_tree.py` passes, as do the tools tests (the Gesture Tree is an eighth card on /tools, after the seven course tools and out of the Playground menus), and doc lint.
- Row 779 in UAT.md, scripted in Playwright: the page loads with no errors on a laptop (1280) and a
  phone (390, touch); Scatter and Gather move the points; a click on a gift opens its polaroid and Esc closes it;
  Use my photo keeps a picture across a reload; Music starts only on a press; the winter season shows baubles and
  "Let it snow"; less motion stops the turning; no sideways scroll. The camera is checked with Chrome's fake camera
  (it loads the model and shows the mirror view); real poses need a real hand, so the UAT says that part wasn't checked.
