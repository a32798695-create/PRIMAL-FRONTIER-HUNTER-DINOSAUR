# Game design

Everything numeric that the code uses lives in `data/**.tres`; the tables here explain intent. `docs/SPEC_RU.md` is the client's text
and wins over this file when they disagree.

## 1. Pillars

1. **The forest is alive.** Animals have errands. The player arrives in the middle of somebody else's day.
2. **Every shot is a decision.** Tracking, wind, noise, cover and shot placement matter more than reflexes.
3. **Long climb.** 15 weapons and 12 dinosaurs cost about 290 000 coins together; a good evening earns 1 000-2 500.
4. **Two different games.** HUNTER is first person, slow, tense and reads tracks. DINOSAUR is third person, physical, loud and about
   territory, hunger and mass.

## 2. World (2048 x 2048 m, centred on the origin, north = -Z, east = +X)

| Territory (id) | Centre x,z | R | Danger | Licence level | Character |
|---|---|---|---|---|---|
| hunter_camps | 60, 520 | 150 | 0 | 1 | Main camp on a river terrace. Spawn, trader, mission board, doctor's tent, watch tower |
| river_valley | 140, 60 | 300 | 1 | 1 | Wide slow river, gravel bars, willows, horsetails, herds drinking |
| grasslands | -480, 620 | 380 | 2 | 1 | Golden open savannah, lone giant trees, rock outcrops, herds seen from afar |
| dense_forest | -420, 60 | 400 | 2 | 3 | Old-growth giants, ferns, moss, fallen trunks, god rays, dark hollows |
| waterfall | 120, -640 | 260 | 2 | 5 | Three-step waterfall, mist, wet rock, pools, cave behind the curtain |
| mountain_forest | -480, -580 | 400 | 3 | 7 | Conifers on steep slopes, ledges, streams, highest viewpoints |
| swamp | 560, 640 | 330 | 4 | 9 | Black water, cypress knees, reeds, fog, boardwalk and dock |
| ancient_ruins | 620, 70 | 250 | 4 | 11 | Overgrown megalithic terraces, arches, colonnades, a sunken temple court |
| rocky_cliffs | 620, -520 | 380 | 5 | 13 | Red canyons, mesas, arches, sparse pines, tyrant's lair with bones |
| hidden_lake | -780, -240 | 190 | 5 | 15 | Crater lake ringed by cliffs; entrances: a cave tunnel and a high pass |

The river starts at the waterfall (about 120,-700), runs south through the valley, passes the main camp on its west bank side and
ends in the swamp and a lake in the south-east corner. Two streams join it, one from the mountain forest, one from the ruins. The
border is natural: impassable ridges in the north, west and east, a wide lake shore in the south. Secondary camps: North Outpost
(-130, -400), Ruins Research Camp (470, 120), Lodge (-560, 330), Swamp Dock (420, 600). At least 6 caves, 12 nests, 8 bone fields,
10 viewpoints, 20 drinking spots, 25 feeding spots, 8 lairs (one per apex/dangerous territory use).

**Licences.** Territories are never walled off. Below the licence level a hunt there pays 40 % and the HUD warns on entry, which makes
levels meaningful and keeps risky shortcuts possible.

**Time and weather.** 24 game hours = 36 real minutes. Night lowers animal sight range but wakes dilophosaurs and sends herds to sleep;
rain hides footsteps, washes old tracks away and makes mud tracks clearer; fog halves sight for everybody; storms make herds nervous.

## 3. Hunter loop

Contract -> travel (compass, map) -> read tracks (footprints, trampled plants, dung, resting places) -> spot and tag with binoculars ->
stalk (wind, noise, cover, light) -> shot -> follow the wounded animal -> claim the trophy -> coins, XP, trophy card -> store.

* **Detection** is a meter 0..1 per animal. Sight depends on distance, field of view, cover, stance, movement, light and weather; hearing
  on noise radius vs. distance and rain; smell on wind direction. 0.35 = curious (looks, sniffs), 0.7 = alarmed, 1.0 = flees, defends or
  attacks according to temperament. Alarm spreads inside the herd with a delay.
* **Shot placement.** Zones: head, heart (chest behind the foreleg), body, limb, armor. Multipliers are per species. Armour is reduced by
  weapon penetration. Wounded animals flee limping, rest, then can be found again: they leave fresh, deeper tracks. No blood, no gore:
  impacts are dust, hide scuffs and sound.
* **Tranquiliser.** Darts add sedation that decays slowly; at the species threshold the animal staggers, lies down and sleeps. Tagging a
  sleeping animal counts as a research trophy (x1.15 coins) and it wakes up later.
* **Trophy payout** = base(reward_min..reward_max by size roll) x rare(2.0 for a 4 % "alpha" or "albino" variant) x quality(1.0..1.4:
  clean kill, heart/head, distance, no alarm) x licence(1 or 0.4) x freshness.
* **Freshness (anti-farm)** per species: 1.0, 0.85, 0.7, 0.5, 0.35, 0.25 for consecutive hunts; one step recovers every 10 minutes of
  play or after hunting two other species. The HUD trophy card shows the factor honestly.
* **Death** costs no owned items: the player wakes up at the nearest discovered camp and loses 5 % of the coins earned in this session
  (never the purse).

## 4. Dinosaur loop

The chosen dinosaur wakes at its nest. Three needs (hunger, thirst, energy) slowly fall; while they are high the dinosaur is strong
(regeneration, damage +, speed +), when one is empty it is sluggish but never dies from it. Activities: eat (plants, carcasses, fish),
drink, rest, mark territory by roaring at scent posts, defend the nest from rivals and hunters, drive hunter patrols out, duel alphas,
lead herd mates home. "Sense" (scent vision) shows trails, food and enemies through foliage. Hunters shoot back, set up ambushes and
flee from roars. Missions scale with the species' tier. Every dinosaur also has five growth stages bought with coins earned by it
(+6 % health, damage and stamina each), so older animals stay worth playing.

## 5. Abilities

| Species | Ability 1 | Ability 2 |
|---|---|---|
| Velociraptor | pounce: leap 9 m, pins small targets | pack_call: two allies for 25 s |
| Dilophosaurus | venom_spit: ranged, blinds and slows 4 s | frill_display: nearby small and medium enemies flee |
| Pachycephalosaurus | headbutt: short charge, big knock-back | adrenaline: +45 % speed 6 s |
| Parasaurolophus | resonant_call: reveals and calms, heals herd | fleet_foot: long sprint without energy cost |
| Stegosaurus | tail_sweep: 200 degree sweep behind and beside | plate_flush: intimidation and regeneration |
| Triceratops | horn_charge: unstoppable line charge | shield_stance: -80 % frontal damage |
| Carnotaurus | ambush_sprint: fastest run in the game 5 s | ram: horned hit that staggers large targets |
| Allosaurus | hatchet_bite: stacking weakness on the target | hunting_fury: faster attacks 8 s |
| Ankylosaurus | tail_club: slow, enormous, stuns | fortify: -65 % damage, rooted |
| Spinosaurus | river_surge: lunge, double range in water | claw_combo: three wide hits |
| Tyrannosaurus Rex | crushing_bite: ignores armour | terror_roar: panic in 45 m |
| Brachiosaurus | ground_stomp: shockwave 14 m | canopy_feast: heals itself and allies |

## 6. Economy

Rewards by tier: small 15-30, medium 40-75, dangerous 100-180, apex 220-350. Missions pay about 1.5-3x a hunt of their level. Level gates
in the weapon store follow the licence levels. Target times for an average player: second weapon after 20-30 minutes, tranquiliser around
1.5 h, DINOSAUR MODE (5 000 saved) after 4-6 h, legendary rifle after 30+ h. Unlocking DINOSAUR MODE requires holding 5 000 coins and does
not spend them. Coins are shared by both modes.

## 7. Art direction

Late-summer prehistoric wilderness, naturalistic, cinematic. Warm low key light against cool shade; greens leaning to olive and moss, never
neon; red-brown trunks; pale mist in hollows. Big scale contrast: giant trees and giant animals against a small human. Equipment: waxed
canvas, oiled walnut, blued steel, brass, worn paint. UI: dark translucent "field glass" panels, parchment-warm text, one amber accent
(#E0A24A), muted teal for information (#6FB3A8), signal red only for danger (#C8553D); condensed capitals for headings; thin topographic lines
as ornament. No emoji anywhere.
