# Brief 2 - Dinosaur Specialist

Dinosaurs are the reason this game exists. The client demands twelve genuinely different animals with detailed skin, weight and behaviour, and explicitly rejects recoloured copies, robotic
motion, sliding feet and capsule stand-ins.

Read first: `docs/SPEC_RU.md` (5, 6, 10, 13, 19), `docs/DESIGN.md` (1, 3, 4, 5, 7), `docs/ARCHITECTURE.md` (all), `scripts/core/data/dinosaur_data.gd`, `scripts/core/damage_info.gd`,
`scripts/core/hitbox.gd`, `scripts/core/interactable.gd`, `scripts/core/world_info.gd`, `scripts/core/events.gd`, `data/dinosaurs/*.tres`.

## Deliverables

### A. Models (`tools/dinosaurs/` -> `assets/models/dinosaurs/<id>.glb`)
Build a real character pipeline in Python and Blender, not primitives glued together. A method that works well without a sculptor:
1. Describe each animal by its skeleton in rest pose plus anatomy: spine curve with cross-section width, height and squareness, ribcage, pelvis, separate muscle masses (thigh, drumstick, calf,
   shoulder, triceps, neck muscles, jaw muscle, tail base), skin folds and throat; a carefully modelled head (skull profile from side and top, snout, brow ridges, cheek, nostrils, eye sockets
   with lids, lips, open mouth cavity with tongue, rows of individual teeth or beak), hands and feet with separate toes, pads and claws.
2. Combine as a signed distance field with variable smooth unions (numba), extract with marching cubes at fine resolution, smooth, then retopologise (Blender QuadriFlow or careful decimation,
   denser at head, hands and joints). Hard parts (teeth, claws, horns, plates, eyes) are separate clean meshes joined into the same object or a second material.
3. UV unwrap with good texel density (head gets more; mirroring left and right is allowed), bake normal, AO and cavity from the dense mesh plus procedural skin displacement evaluated in rest-pose
   space: cell-pattern scales whose size varies by body region, larger feature scales and osteoderms in rows, wrinkles across joints, neck and belly folds, veins on thin skin.
4. Colour maps painted procedurally in 3D rest-pose space, so there are no seams: species palette, counter-shading, species-specific pattern (stripes, blotches, saddles, spots, face markings),
   scale-level variation, dust on feet and belly, darker creases, keratin for claws and horns with growth rings. ORM map with roughness variation (wet mouth, glossy eyes, dry back).
Identity checklist (from real reconstructions): Velociraptor slender, long stiff tail, sickle claw raised, folded long hands, a feather crest and arm feathers as textured cards are welcome.
Dilophosaurus twin head crests, notch in the snout, slim; a neck frill that can open. Pachycephalosaurus thick dome with bony knobs, short arms, bipedal. Parasaurolophus long backward crest,
duck bill, deep tail, walks on four and runs on two. Stegosaurus alternating kite plates, arched back, tiny low head, four tail spikes. Triceratops three horns, solid frill with epoccipitals, beak,
barrel body. Carnotaurus two brow horns, short deep skull, almost useless arms, rows of bumps, very athletic legs. Allosaurus brow crests, long narrow skull, strong three-fingered arms.
Ankylosaurus wide and flat, armour plates in bands, tail club. Spinosaurus tall sail, crocodile snout with conical teeth, long arms, paddle tail. Tyrannosaurus huge deep skull, thick neck, tiny
two-fingered arms, massive thighs. Brachiosaurus neck carried high, front legs longer than back legs, column feet, high nostril bump.
Real proportions and the sizes in the data files. Three variants through shader parameters: normal, alpha (scarred, darker, +12 % size), albino.

### B. Rig and animation
* Up to 64 bones, consistent names across species (`root`, `pelvis`, `spine_01..`, `neck_01..`, `head`, `jaw`, `tail_01..`, `thigh.L`, `shin.L`, `metatarsal.L`, `foot.L`, `toes.L`, `clavicle.L`, `upperarm.L` ...,
  `eyelid.L/R`). Weights derived from the same anatomy (smooth, max 4), no collapsing knees or candy-wrapper tails. Test extreme poses.
* Clips per species, in place, 30 fps, authored by a gait generator with real gait patterns (bipedal stride, quadruped lateral sequence walk, trot or gallop where appropriate) and leg IK so that
  planted feet do not move relative to the ground: `idle`, `idle_look`, `walk`, `run`, `turn_left`, `turn_right`, `eat`, `drink`, `rest_down`, `rest`, `rest_up`, `alert`, `roar`, `attack` (bite or gore or tail), `attack_2`,
  `hurt`, `death`, `sleep`, plus ability clips. Store stride length per gait so that playback speed = ground speed / natural speed.
* Mass: pelvis drop and roll over the supporting leg, delayed head stabilisation, tail counter-swing with follow-through, belly and throat secondary motion, slow starts and stops for giants, quick, twitchy
  saccades for raptors. Breathing in every idle. No two species may share a walk.
* Runtime layers as `SkeletonModifier3D`s with distance LOD: spine and tail bend into turns, head look-at with limits, feet and body aligned to slopes (Godot 4.8 has `TwoBoneIK3D`, `LookAtModifier3D`,
  `SpringBoneSimulator3D`), blinking, impact flinch. Turning happens with steps, never pivoting on the spot like a turret.

### C. Runtime (`scripts/dinosaurs/`, `scripts/ai/`)
* `Dinosaur` (root of each species scene) owns body, locomotion, animation, hit zones, health, sedation, attacks, abilities, sounds (`Audio` ids), footprints, trophy. It takes *intents* (direction, pace, attack,
  ability, look target) from a swappable brain: `AiBrain` or `PlayerBrain`. Contract in ARCHITECTURE.md 5.
* Locomotion on `WorldInfo` heights with acceleration, mass dependent turning, slope limits, wading and swimming, steering around `obstacles_near()`; physics bodies only close to the player.
* Perception: sight (range, field of view, cover, stance, motion, light, weather), hearing (`Events.noise_emitted`), smell (wind), memory of last known position, detection meter 0..1 with stages, alarm
  propagation. Emit `dinosaur_alert_changed`.
* Behaviour with all states from SPEC 6: Idle, Walking, Running, Eating, Drinking, Resting, Searching, Investigating, Detecting, Escaping, Attacking, Defending, Returning to Habitat. Daily rhythm, real errands
  (feeding spots, water, resting places from `WorldInfo.pois`), herds with leaders, spacing and alarm, flanking raptors, triceratops forming a wall around the young, a tyrant that patrols its territory and roars, predators
  hunting herbivores, animals fleeing storms and gunfire, scavenging. Individual personality offsets.
* Population: about 50 herds live on the whole map as light records that travel between errands; they become real animals near the player and dissolve back far away. Limits from `max_dinosaurs` and `dinosaur_distance_m`.
  Update rates fall with distance (full, 10 Hz, 2 Hz); off-screen animation stops. Budget: 1.5 ms on a phone for 20 animals. Expose the `DinosaurPopulation` API.
* Player dinosaur: `player_dinosaur.tscn` with a weighty third-person orbit camera (distance and height scale with the species, collision, speed FOV, footstep shake for giants), same body and animations, `PlayerBrain`, needs (hunger, thirst,
  energy -> buffs), eating, drinking, resting, scent marking, roar, sense vision, target assist, all 24 abilities of DESIGN.md 5 with real effects, cooldowns (`Events.ability_cooldown`) and their own animation, growth stages. AI animals react to the
  player's dinosaur by species and size. AI animals use their abilities too.
* Effects `dino_*` and everything through the pools.

### D. More species
Only after all twelve are excellent: Compsognathus swarms, Gallimimus flocks, Pteranodon overhead, Iguanodon or Therizinosaurus.

## Milestones
* **M1**: pipeline proven, four species complete with textures, rig and clips (Velociraptor, Parasaurolophus, Triceratops, Tyrannosaurus Rex), `Dinosaur` with AI brain, perception, herds and population, hit zones, death, trophy, `set_preview`, playable
  velociraptor with both abilities.
* **M2**: all twelve species, all abilities, needs, growth, player dinosaur complete. **M3**: polish, balance, extra species.

## Verify
For each species render a turntable (side, front, three-quarter, head close-up) and a strip of 8 phases for walk and run with the ground line visible; open them and compare with your knowledge of the animal. Look for: blobby undefined shapes, missing
muscles, toy-like heads, noise instead of scales, stretched texels, UV seams, feet through the ground, sliding. Render the animals also in the distance: the silhouette alone must tell the species.
