---
title: What can 36,000 points of light become?
seo_title: "Build an interactive Christmas tree with AI: 4 prompts"
crumb: Gesture Tree
description: "Build an interactive Christmas tree with AI: four prompts to copy, what the first one made in about six minutes, and what I learned making my own."
question: how to build an interactive christmas tree with ai
tldr: "You can build a Christmas tree that bursts into a galaxy by pasting four prompts into an AI coding tool, one at a time: the tree, your hands, the gifts, the music. The first one took a fresh AI session about six minutes. Below are all four, three more for when it's almost right, and how I made mine."
hero:
  file: interactive-christmas-tree-with-ai-hero.html
  text: "A Christmas tree made of points of light on the left, and the same points as a spiral galaxy on the right, with gift boxes in both."
story: starlight
track: made
kind: Story
units: []
date: 2026-12-25
updated: 2026-12-25
keywords: [interactive christmas tree, ai coding prompts, particle christmas tree, hand gesture control]
about: Building an interactive Christmas tree with AI prompts
cards:
  - {n: "4", text: "prompts to build your own tree, ready to copy"}
clips:
  hand: {file: hand.mp4, w: 1078, h: 1166, text: "My hand opens and the tree on my laptop scatters into stars. A fist brings it back."}
  scatter: {file: scatter.mp4, w: 1080, h: 1080, text: "The tree bursting into stars."}
  pinch: {file: pinch.mp4, w: 1078, h: 1166, text: "A pinch opens a gift, and another pinch opens the next one."}
  one-prompt: {file: one-prompt.mp4, w: 1440, h: 1080, text: "The tree made by prompt 1 scatters into a spiral galaxy and comes back."}
  four-prompts: {file: four-prompts.webp, w: 1440, h: 406, text: "The same tree after all four prompts, with gifts on its branches and in its galaxy."}
---
[clip: hand]

Mine became a Christmas tree that explodes when I open my hand.

That's my hand, reflected in my laptop. The tree blows apart into a galaxy, and when I make a fist, every light flies back to its branch.

I've done this an embarrassing number of times now.

I made it mostly by complaining to two AI models. The [prompts to build your own](#four-prompts-to-build-your-own) are further down.

## The first version was almost too good

I gave 6.3 Astra one prompt. It came back with a glowing tree made of particles, music, gifts you could put your own photos in, and hand control through the camera. One shot, about 1,100 lines of code. I figured I was 90% done.

I was not 90% done. The tree is about 5,100 lines today. The last 10% took almost four times as much code as the first 90%.

I did that stretch with Opus 5.5, then 5.6 near the end, over more than 30 versions. I rarely told it how to fix things. I just kept typing messages like these (typos and all):

- "boxes are not hanging in the right place"
- "is fist and pinch the right image?"
- "can we make santa sleigh looks more real?"
- "how many atoms we have?"

My fist icon really was bad. It looked like a hand with four short fingers and a dash.

The two models have different personalities. Astra is the friend with wild ideas and good taste. Opus will redraw your fist icon and not sigh about it. I'd bring them in that order again.

## What's going on in there

The tree and the galaxy are the same dots. There are 36,000 of them on a phone and 103,000 on a laptop, and each one knows two places: its spot on the tree and its spot in the sky. Opening your hand sends them from one to the other.

[clip: scatter]

An earlier version drew 12,000 dots and was already getting choppy. Moving the drawing to the graphics card is what got it past 100,000.

For the hands, I used MediaPipe, which is free and open source from Google. It finds 21 points on your hand. It knows what a fist is but has no idea what a pinch is, so the tree measures the gap between your thumb and your index finger. You also have to hold a pose for a moment, or one badly read frame would blow up your tree while you're scratching your nose.

[clip: pinch]

The carols are written in the code as notes and chords, and a tiny band of music box, piano and strings plays them while you watch.

## Four prompts to build your own

Paste them one at a time into whatever AI coding tool you use, and look at what you get before you send the next one.

### Prompt 1: the tree and the galaxy

> Build me an interactive Christmas tree as one HTML file I can open in my browser.
>
> The tree is made of tens of thousands of tiny glowing points of light. It stands in a deep blue and purple night sky, with a gold star on top and a ribbon of light winding around it. It turns slowly, and I can drag to turn it myself.
>
> When I press Space or tap a button, the tree bursts apart, and every point flies out to become a star in a slowly turning spiral galaxy. When I press again, every point flies back to its own place and the tree forms again. The flight should take about two seconds and feel smooth and a little magical.
>
> Draw the points on the graphics card so it stays smooth on a laptop and a phone. Use no image files and nothing I have to install.
>
> Inside those rules, the look is yours: surprise me. Before you finish, open the page, check it for errors, and look at it on a wide screen and a phone screen.

A fresh AI session turned that prompt into this in about six minutes:

[clip: one-prompt]

It doesn't look like mine, and I'm a little jealous of that spiral.

### Prompt 2: your hands

> Now let me control the tree with my hand through the camera. An open palm bursts it into stars. A fist brings the tree back. Use Google's MediaPipe to read my hand, and check the finger positions yourself when it isn't sure of the pose.
>
> Only turn the camera on when I press a "Hand gestures" button, keep the video on my device, and show me a small preview of myself. A pose has to hold for a moment before it counts, and quick flickers between poses should do nothing. If I say no to the camera, everything else should still work. Tell me how to open the page so the camera is allowed.

### Prompt 3: the gifts

> Hang six small gift boxes in the branches, spread around the tree so they don't bunch up. When I tap one, it opens and shows a picture and a short note. Draw six pictures and write six notes to start with, big enough to read on a phone. Let me put in my own photo and words for each gift. My photos must stay on my device. When the tree bursts, the gifts fly out with the stars, and I can still open them there.

### Prompt 4: the music

> Add a music button that plays Jingle Bells like a soft music box. Don't use an audio file: write the tune in code as notes, with quiet chords under it, and loop it. Start the sound only when I press the button. Then check that everything from before still works.

After all four, that tree was about 1,200 lines long and had presents floating in its galaxy:

[clip: four-prompts]

## Three prompts for when it's almost right

When you don't know which way to take it:

> Don't change anything yet. Show me three different looks for this tree as pictures, side by side with the one I have now. Say which one you'd pick and why.

When you've seen something you love (attach a picture or a clip):

> Here's a galaxy I love. Why doesn't ours look like this? List the differences you can see, then fix the biggest one.

When one thing bugs you:

> The gift boxes look like they're floating next to the tree. Make them look like they hang from the branches. Leave everything else alone.

## What I'd do again on any app

Ask for the whole thing first. Describe what a person will see and do, and leave room for the AI to surprise you. You'll know in ten minutes if the idea makes you grin. If it does, switch to fixing one thing per message.

My galaxy looked thin next to the ones I liked. What fixed it was showing the AI a picture of one I loved and asking why ours didn't look like that.

I also found eight ideas I wanted to borrow from another app. Before any code, I asked for before and after pictures of all eight. Then I said "build all 8", with a few changes that were easy to make because nothing was built yet.

Try it on a real phone. On mine, the button to close a gift was cut off, and with an iPhone set to silent there was no music. I'd never have caught either one on my laptop.

One feature worked fine and I deleted it anyway. For about an hour, you could put your photos in the gifts and send them to a friend. Then I looked at what that needed: people signing in, and me keeping their family photos on my server. For a Christmas tree! I took it out. Your photos now stay on your own device, and so does the camera video.

## Go blow up a tree

It's free and there's no sign-up. If you'd rather not turn on your camera, a mouse or a finger works too: [open the Gesture Tree](/art/gesture-tree).

The code is open source, so take whatever is useful: [the tree on GitHub](https://github.com/leofuxiaohui/gesture-tree).

I also teach people to build AI agents, in [a free hands-on course](/).

If you make a tree, please [reply with it on X](https://x.com/ran_fu_maker/status/2135638243341431217). I want to see what yours does when you open your hand.
