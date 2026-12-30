# Saravana Kumar — "After Hours" portfolio

A portfolio that starts in a night studio and continues inside the computer on its desk. A realistic 3D character walks in, says hello, sits down and types. Scroll, and the camera goes over his shoulder, through the pixels of his monitor and down the display cable onto a motherboard. There every section of the page has its own station: the processor (About), the memory (Experience), the graphics chip (Work), twenty labelled chips (Toolkit) and the optical link out (Contact).

## Run

```sh
npm install
npm run dev      # http://localhost:5173
npm run lint
npm run build    # outputs dist/ (Netlify publishes this)
npm run preview
```

On Windows PowerShell with script restrictions, use `npm.cmd`.

## Stack

React 19 · Vite · Tailwind CSS v4 · three.js + React Three Fiber · GSAP (ScrollTrigger) · EmailJS. The 3D assets are built offline with Blender's Python module.

## What's where

| Path                                                               | What it does                                                                                                                                                                                  |
| ------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/data/`                                                        | **All content.** Identity, about, experience, projects, skills, captions of the ride. Edit text here, not in components.                                                                      |
| `index.html`, `src/lib/boot.js`                                    | The loader: a photo of the dark studio whose lights go on as loading advances.                                                                                                                |
| `src/lib/journey.js`                                               | Turns the scroll position into a place on the trip. Camera, light and electricity follow that one number.                                                                                     |
| `src/components/sections/`                                         | Hero, About (a desktop with a working terminal), Experience (commit graph), Projects, Skills, Contact (chat).                                                                                 |
| `src/components/world/WorldLayer.jsx`                              | The one canvas behind the whole page, and when it may rest.                                                                                                                                   |
| `src/three/World.jsx`                                              | Sets up the 3D world, prepares it behind the loader, then brings in the computer's inside.                                                                                                    |
| `src/lib/travel.js`, `src/components/layout/SectionTransition.jsx` | Choosing a section: the camera's flight there and what the page does meanwhile.                                                                                                               |
| `src/three/world/`                                                 | The studio: the illuminated name (`Sign.js`), baked light, rain on the window, floor mirror, live screens, clickable objects. Also the render loop and picture pipeline shared by all worlds. |
| `src/three/character/`                                             | The character. `Director` runs the story, `Gaze`, `Face` and `Hands` layer looking, speaking and typing on top of the recorded motion. `Voice` plays what he says, `Mouth` forms the sounds.  |
| `src/lib/sound.js`                                                 | The one way out for all sound: browser permission, the sound button, silence in hidden tabs.                                                                                                  |
| `src/three/machine/`                                               | The ride through the cable and the motherboard: electricity, chips, fans, camera route.                                                                                                       |
| `src/three/camera/CameraRig.jsx`                                   | The studio camera, from the loader's photo to the dive into the monitor.                                                                                                                      |
| `src/three/layout.js`                                              | Positions in the room and the camera's shots, in metres.                                                                                                                                      |
| `src/assets/studio/`, `machine/`, `loader/`                        | Built files. The scripts in `scripts/` make them (see below); don't edit them by hand.                                                                                                        |

## How it works

**The light is baked, the switches are real.** Each light in a world (lamp, neon, monitor, PC and so on) was path-traced on its own and stored in light maps and vertex colours. The shader adds them up, so switching off the lamp also takes away the light it bounced around the room. Reflections come from a photo of each world; the parquet has a real mirror.

**One clock.** Story, camera, typing and physics advance together, so a slow frame slows the scene instead of tearing it. A letter appears on the monitor when its key goes down under the right finger.

**He speaks, and the lips follow the loudspeaker.** Every line is a recording with notes: which sound and which word is heard when. While he talks, the picture takes its time from the audio clock, minus the delay of the loudspeaker, so mouth, nods and the words lighting up in the bubble cannot drift from the voice. Each sound has a mouth shape of its own and neighbouring sounds blend, but on "m", "b" and "p" the lips always close. With the sound off he mouths the same lines.

**Sound needs a yes.** Browsers keep a page silent until the visitor clicks, so the loader ends with "Enter with sound / Without sound". Without an answer he goes in quietly after nine seconds, and the voice joins at the first click. The answer is remembered; the round button in the hero changes it.

**Menus fly.** Choosing a section sends the camera along the same route as scrolling, only much faster: out of the room, through the cable, across the board. The page jumps while it is out of sight. Going back up plays in reverse.

**The headline is an object.** The name in the hero is a sign with metal letters and lit faces. It hangs exactly where the page has its `<h1>`, which stays there for screen readers and for browsers without WebGL.

**Only what is seen gets drawn.** The studio, the cable and the board share one canvas and only one of them is drawn at a time. The canvas rests in hidden tabs, behind windows that cover it, and when nothing moves. If a device cannot keep up, `quality.js` lowers the internal resolution in small steps.

**The loader is the scene.** `index.html` shows the photo before any script arrives. Every finished step switches on one light, and the switches on the plate work by hand too. The live scene then starts on exactly the picture in the photo. After five seconds visitors can go in without waiting.

**For everyone.** The pause button stops everything that moves by itself. With `prefers-reduced-motion` the studio is a still picture and the page below it is flat. Without WebGL a photo takes its place. All content works by keyboard and screen reader in every mode.

## Developer helpers

On the dev server only; they are stripped from production builds.

- `?cam=x,y,z,tx,ty,tz` pins the studio camera.
- `window.__place = 2` holds the trip at one place (`0` hero, `0.5` monitor, `0.78` board, `2` About … `6` Contact); `undefined` releases it.
- `window.__photograph` takes the pictures described below.

## Rebuilding the 3D assets

Only needed to change the models or their light. You need Python with `bpy` (5.3), `numpy`, `scipy`, `pillow`, `fonttools`, `brotli` and `skia-pathops`, and the sources listed under Credits. `<…>` are folders of your choice outside the repository.

### Studio

Textures go into `<assets>/tex/<name>/`, models (glTF) into `<assets>/model/<name>/`.

```sh
python scripts/studio/art.py node_modules/@fontsource-variable <assets>/art src/assets/studio/studio.json   # posters, rug, key legends, fonts
python scripts/studio/atlas.py <assets>/model <assets>/atlas
python scripts/studio/city.py --out city.png --width 2048
python scripts/studio/build.py --assets <assets> --city city.png --out studio.blend
python scripts/studio/bake.py prepare studio.blend <work>
python scripts/studio/bake.py light <work> lamp --samples 80 --vsamples 160   # then base decor monitor key neon pc lightning
python scripts/studio/bake.py ao <work>
python scripts/studio/export.py <work> <export>
node scripts/studio/pack.mjs <export>/room.raw.glb src/assets/studio/room.glbz
node scripts/studio/pack.mjs <export>/chair.raw.glb src/assets/studio/chair.glbz
python scripts/studio/webtex.py <assets> <export> city.png src/assets/studio
cp <export>/studio.json src/assets/studio/
```

After changing one small thing, `bake.py light … --only vtx --objects <bucket>` lights just that part again and keeps the rest.

### Motherboard

```sh
python scripts/machine/pcb.py <assets>/art/mesh-font.ttf <assets>/art/mono-font.ttf <art>
python scripts/machine/build.py --art <art> --out machine.blend
python scripts/studio/bake.py prepare machine.blend <work>   # then `light` for each group, as above
python scripts/studio/export.py <work> <export> machine
node scripts/studio/pack.mjs <export>/machine.raw.glb src/assets/machine/machine.glbz
python scripts/machine/webtex.py <art> <export> src/assets/machine
cp <export>/machine.json <art>/routes.json src/assets/machine/
```

### Character

Its likeness comes from a 3D model of Saravana, `src/assets/3D-model.glb`. That file (34 MB) is only the source for these scripts, so it is not part of the repository; the site never loads it. `likeness.py` pulls an animated base head onto the model's face, so blinking, speech and gaze keep working, `hair.py` turns its hair and beard into thin strands, `teeth.py` models the teeth and gums, and `textures.py` carries the skin tone over to neck, arms and hands. `face-points.json` holds matching points on both faces; it has to be made again for another model.

Skeleton, body, clothes and motion come from the [Rocketbox repository](https://github.com/microsoft/Microsoft-Rocketbox): the avatar `Male_Adult_08` (`_facial.fbx` and textures) and the male clips `idle_neutral_01`, `walk_neutral_01`, `walk_stop`, `turn_left_120`, `turn_right_90`, `wave_01`, `gestic_talk_relaxed_01`, `sit_down_chair_left`, `sit_chair_idle_neutral_01`, `sit_table_idle_neutral_01`, `sit_table_idle_touch_hair`, `sit_table_gestic_thoughtful`.

The shirt gets its folds from a cloth simulation. `cloth.py` lets it settle in three poses (standing, typing, waving) and stores each as a shape; `src/three/character/Drape.js` blends them by how the limbs are held and adds breathing and a swinging hem.

He types for real: `src/three/world/typist.js` plans the next keys, and `src/three/character/Hands.js` sends each fingertip to its own cap so that it lands when the letter appears. The heights of the caps come from `scripts/studio/desk.py`; change both together.

```sh
node scripts/avatar/extract.mjs mesh Male_Adult_08_facial.fbx <dump>/a08
node scripts/avatar/extract.mjs clips <dump>/clips <clip.fbx>...
python scripts/avatar/assemble.py <dump> src/assets/3D-model.glb <out>
python scripts/avatar/textures.py <Male_Adult_08 textures> src/assets/3D-model.glb <out>/avatar.npz src/assets/studio
python scripts/avatar/performance.py <dump>/clips <out>/avatar.npz <out>/motion.npz
for pose in stand type wave; do
  python scripts/avatar/cloth.py <out>/avatar.npz <out>/motion.npz $pose <out>/cloth_$pose.npz
done
python scripts/avatar/pack-avatar.py <out>/avatar.npz <out>/raw.glb <out>/motion.npz <out>/cloth_stand.npz <out>/cloth_type.npz <out>/cloth_wave.npz
node scripts/avatar/pack-avatar.mjs <out>/raw.glb src/assets/studio/avatar.glbz
```

### Voice

What he says is written in `src/data/site.js`. A line that was never recorded still works, but silently: he mouths it letter by letter, and the dev console says so. To record one, add it with its pronunciation to `scripts/voice/lines.json` (the text must match exactly), then:

```sh
pip install onnxruntime lameenc numpy scipy
python scripts/voice/speak.py <model dir> src/assets/voice [id ...]
```

This runs [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) on your own computer; `speak.py` says which files the model folder needs. It writes the MP3s and `voice.json`, the notes for the lips. The welcome is cut to fit his moves: "hello" has about 2.4 seconds, the introduction about 4.8.

### Sign and logo

```sh
python scripts/studio/sign.py node_modules/@fontsource-variable/syne/files/syne-latin-wght-normal.woff2 sign.raw.glb src/assets/studio/sign-light.webp
node scripts/studio/pack.mjs sign.raw.glb src/assets/studio/sign.glbz
python scripts/brand/logo.py <renders>
python scripts/brand/pack-logo.py <renders> src/assets/brand public
```

The outline of the mark is in `scripts/studio/shapes.py`. The chair, the guitar, the logo, `public/favicon.svg` and the loader in `index.html` all use it.

### Photos

The reflections and the loader show the finished worlds, so take them again after any visible change. In the console of the dev server:

```js
await __photograph.room() // room-light.png and irradiance.json
await __photograph.board() // board-light.png
await __photograph.stills() // the loader's shots
await __photograph.desk() // with reduced motion emulated: the picture for browsers without WebGL
```

Save the first two as WebP next to the other files of their world. `python scripts/studio/stills.py <shots> src/assets/loader` turns the rest into the loader's pictures and light masks.

## Contact form

The chat in Contact sends through EmailJS. Its keys are in `src/data/site.js`. Keep the field names `user_name`, `user_email` and `message`: the EmailJS template depends on them.

## Credits

- Character: face, hair, beard and skin tone after Saravana's own 3D model. Skeleton, body, clothes and motion: [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox), MIT licence (`public/licenses/rocketbox.txt`), reworked as described above.
- Voice: a blend of two voices of [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), Apache 2.0 licence. It is a synthetic voice, not a recording of Saravana.
- From [Poly Haven](https://polyhaven.com), CC0. Models: `desk_lamp_arm_01`, `Camera_01`, `boombox`, `brass_diya_lantern`, `modern_wooden_cabinet`, `potted_plant_02`, `potted_plant_04`, `wall_clock`, `pachira_aquatica_01`, `carved_wooden_elephant`, `rubber_duck_toy`, `stationery_supplies`. Textures: `herringbone_parquet`, `smoked_walnut_veneer`, `beige_wall_001`, `polar_fleece`, `rough_linen`, `brown_leather`, `scuba_suede`, `curly_teddy_natural`.
- Everything else in both worlds, including the guitar, the PlayStation 5 and its controller, is modelled by the scripts in `scripts/`. PlayStation and DualSense are trademarks of Sony Interactive Entertainment, which has nothing to do with this site.
