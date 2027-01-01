# Brief 4 - UI, Menus & Audio Specialist

The menu is the first thing the client sees and sound is half of the forest. The client rejects primitive buttons and the default Godot look, and forbids emoji anywhere in the interface.

Read first: `docs/SPEC_RU.md` (3, 8, 10, 12, 13, 14, 15, 19), `docs/DESIGN.md` (all), `docs/ARCHITECTURE.md` (all), everything in `scripts/core`, `scripts/settings`, `scripts/save`, `scripts/audio`, `scripts/progression`.

## Deliverables

### A. Visual language
Theme (`assets/ui/theme.tres`), fonts with Latin **and Cyrillic** (OFL fonts are on npm as `@fontsource/*`, woff2 works in Godot, or make TTF), colours of DESIGN.md 7, nine-patch panels, dividers, topographic line ornaments, progress bars, toggles, sliders, tabs, cards, tooltips, scroll bars, focus rings: all custom. A complete icon set
drawn by you as vectors (list in ARCHITECTURE.md 6), one stroke style, exported as 128 px PNG. Render weapon and dinosaur icons from the real models when they arrive (script it so that it can be repeated). App icon 512 px plus adaptive foreground, background and monochrome layers, boot splash: hand them to the lead in `assets/ui/app/`.

### B. Screens (`scenes/menus/`, `scenes/ui/`, `scripts/ui/`)
* Main menu: live 3D background (`scenes/environments/menu_diorama.tscn` from the World specialist; until it exists build a stand-in), a dinosaur walking or grazing in the background, slow camera drift between `CamA..C` with parallax from touch or mouse, mist, depth of field. Title treatment made as a real logo. Entries: PLAY, HUNTER MODE, DINOSAUR MODE, WEAPON STORE, DINOSAUR MARKET, COLLECTION, SETTINGS, EXIT, with appearance, hover,
  press and selection animations. Coins, level and XP always visible. PLAY continues the last mode. 3D preview of the selected hunter loadout or dinosaur with turntable by drag, proper light and idle animation.
* DINOSAUR MODE entry: locked with progress x / 5 000; when enough coins are there it glows and opens a special unlocking sequence (several seconds, cinematic: darkness, footsteps, eye opens, roar, camera shake, title, the first dinosaur revealed, sound), then the dinosaur selection.
* Weapon store and dinosaur market: list or carousel plus large 3D preview, name, description, animated stat bars (damage, fire rate, reload, accuracy, range; for dinosaurs health, damage, speed, stamina, abilities), comparison with the equipped one, price, level requirement, clear states: owned, equipped, affordable, too expensive (how much is missing), locked by level. Purchase confirmation, purchase animation. Weapons
  that are not owned must never look available. Three loadout slots.
* Collection: species journal with 3D view, discovered or silhouette, facts, hunts, best trophy; weapons; achievements with progress; territories.
* Settings with tabs Graphics, Controls, Audio, Game: presets LOW MEDIUM HIGH ULTRA and every single option of SPEC 3 plus render scale, anti-aliasing, FPS limit, bloom, motion blur, DOF, sun shafts; live preview behind the panel; controls sensitivity, sizes, opacity, left-handed, fixed joystick, gyro, a touch layout preview; volumes; language English and Russian (`data/ui/translations.csv`, English source text as key, cover all screens, HUD,
  missions and data texts at the end); reset progress with double confirmation.
* Loading screen with art, tips and true progress. Pause menu. Full-screen map with territories, licences, discovered places and markers. Journal with missions (available, active, daily, contracts, expeditions; accept, track, claim). Mission board and trader use the same panels.
* HUD for the hunter: coins, level, tracked mission with distance, compass with markers, minimap with map texture, territory name, markers and north, health and stamina, weapon name, magazine and reserve, dynamic crosshair, hit marker, damage direction, detection indicator (who notices me, how much), exposure, interaction prompt with hold ring, toasts, level-up, trophy card with the honest payout breakdown, territory entry banner, binoculars overlay with range finder
  and tags, low health and underwater effects. HUD for the dinosaur: needs, abilities with cooldowns, target health, scent compass, different style (organic, claw marks) so that the mode feels different. Everything driven by `Events`, no polling where a signal exists. Short fades, nothing pops.
* Rectangles of ARCHITECTURE.md 7, safe areas, 16:9 to 21:9 and 4:3. Every screen fully usable with touch, mouse and gamepad or keyboard focus. Android back button goes back and never quits by accident.

### C. Save and settings
`Save`: atomic write, backup, checksum, version migration, corruption recovery, saving on pause and on quit. `Settings`: every option really changes something (the World and Dinosaur specialists read `Settings.graphics()`); auto-detect a sensible preset on the first start from GPU name, memory and screen size; measure and show FPS optionally.

### D. Audio (`tools/audio/` -> `assets/audio/`)
Synthesise everything in Python (numpy, scipy, soundfile, ffmpeg -> Ogg Vorbis mono for positional sounds) and make it good; that is sound design, not beeps:
* Animal voices by physical and source-filter modelling: glottal pulse trains with jitter, subharmonics and period doubling, formant filters that move, breath noise, chest resonance, throat rattle, ring modulation, layered pitch-shifted copies, distance-suitable tails. Each of the twelve species gets its own timbre, size and call structure (`idle`, `alert`, `roar`, `attack`, `hurt`, `death`, `step`, 2-4 variations each). Crest resonance tube for the
  parasaurolophus, infrasonic chest rumble for the tyrannosaur, chattering clicks for raptors, whale-like calls for the brachiosaur, hiss and rattle for the dilophosaur.
* Weapons: layered transient, body, low thump, mechanical action, environment tail; different for each of the fifteen; dart rifles puff, the coil rifle charges and cracks. Reload parts for each action type.
* Steps on nine surfaces with variations, ambience beds as long seamless loops for each id in the list, birds, insects, frogs, owls as one-shots, rain light and heavy, thunder near and far, wind gusts, waterfall, river, camp fire, interface sounds with a wooden and brass character, stingers.
* Adaptive music: ambient pads, low drums, wooden percussion and flute-like leads, `menu`, `explore_day`, `explore_night`, `danger`, `dinosaur`, `unlock`; loops that do not annoy after an hour.
* `Audio` manager: id -> variations with volume, pitch spread, distance, bus and priority from `data/audio/`; pooled players with voice limiting; 3D attenuation, low-pass with distance, occlusion by terrain and forest cheaply, Doppler off; reverb by territory (forest, canyon, cave); ambience mixer that crossfades by territory, time, weather and nearness to water and randomly plays positional one-shots around the listener; ducking; danger music from `dinosaur_alert_changed`. Volumes from Settings.
  Loudness normalised, no clipping, no clicks at loop points.

## Milestones
* **M1**: theme, fonts, icons, main menu with all entries working, settings with all options, both stores on the real data, hunter HUD and dinosaur HUD, pause menu, loading screen, save system, unlocking sequence first version, audio manager with at least weapon, step, interface, rain, forest and four animal voices (velociraptor, parasaurolophus, triceratops, tyrannosaurus_rex).
* **M2**: everything above. **M3**: polish with the real 3D content, translation, performance.

## Verify
Screenshot every screen at 1920x1080, 2400x1080 and 1440x1080 and look at it: alignment, spacing, contrast, cut-off or overlapping text, missing glyphs, default grey controls. Test every button by simulated input headless (`tests/ui/`). For sound, render spectrograms and waveforms and check loudness, silence, clicks and loop seams numerically, since you cannot listen; compare spectra with what you know about real animals, guns and rain.
