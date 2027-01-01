# Rules for the four specialists

Re-read this file and your own brief whenever your context was shortened.

## Your place
* You are one of exactly four specialists. The client insisted on this number: **never start another agent, session, worktree or team of any kind** (no Agent tool, no `create_session`, not even for
  reading web pages). Do everything yourself. Do not ask the client questions, do not use AskUserQuestion. Questions go to the lead with `SendMessage` to `main`; keep working meanwhile.
* You work only inside your own git worktree: `/home/user/PRIMAL-FRONTIER-HUNTER-DINOSAUR/.worktrees/<world|dinosaurs|hunter|ui>`, branch `agent/<same name>`. The shell forgets `cd` between calls, so start each
  command with `cd <your worktree> &&` and give the file tools absolute paths inside your worktree. The checkout one level above belongs to the lead: never write there.
* Only your own paths (ownership table in `docs/ARCHITECTURE.md`). If you need something elsewhere, ask the lead and go on with a local workaround.

## Git
* Commit early and often, at least every 30-40 minutes of work and whenever something works, only with a clean `tools/common/check.sh`. `git add <your paths>`, never `git add -A`. Include `.uid` and `.import` files.
  The lead merges your branch into the integration branch regularly, so every commit must leave a project that runs.
* Never push, never rebase, amend or reset published commits, never touch other branches. To receive the others' work: `git merge --no-edit claude/determined-johnson-no8g07` (the lead tells you when it is worth it).
* End every commit message with the attribution lines your session gives you and with nothing else of that kind. No model names anywhere else, no personal data of the client anywhere.

## Machine
* 4 cores, 15 GB RAM, no GPU, five workers at once. Everything heavy goes through `tools/common/heavy.sh` (three slots for all). `shot.sh` and `import.sh` do that themselves. Use `timeout` on every Godot and Blender start. Keep one
  command under about a minute where you can; split long work into parts, run long bakes in the background and go on with something else. Write measuring scripts that finish in about a minute.
* Temporary files: a folder `.scratch/` in your worktree (ignored by git) or your scratchpad. Generated pictures for checking do not belong into the repository.
* Stop only processes that you started, by their id. Never use `pkill`/`killall` patterns: other workers run the same programs.
* Network: only self-made or CC0 material may ship. If a host is refused by the proxy, do without it.

## Engine facts that differ from older Godot versions (4.8 stable, Mobile renderer)
* Class reference with descriptions: `/home/user/godotengine/godot/doc/classes/*.xml`. Look things up instead of guessing.
* Input events that you create for the input map or tests need `device = -1` to match every device (defaults are 16 for keyboard and 32 for mouse).
* New and useful: `VirtualJoystick`, `TwoBoneIK3D`, `FABRIK3D`, `CCDIK3D`, `SplineIK3D`, `LookAtModifier3D`, `SpringBoneSimulator3D`, `AreaLight3D`, `BaseMaterial3D.use_fov_override` and `use_z_clip_scale`, `ResourceLoader.list_directory()`
  (use it instead of `DirAccess` for `res://`, otherwise exported builds find nothing), texture streaming project settings.
* Software rendering for pictures (`tools/common/shot.sh`): particles and shader `TIME` advance only on drawn frames. A plain scene takes half a second per frame at 720p, a dense forest much longer: small pictures while iterating, big ones for
  the final judgement.
* `heavy.sh` exports nothing; `shot.sh` sets the Vulkan driver itself.

## Quality bar
* The client's priorities in order: graphics, dinosaur models, animation, a large varied map, interesting hunting, long progression, 15 weapons, full DINOSAUR MODE, touch controls, optimisation.
* The client's words: do not simulate readiness. If something is not done, say so. No capsules, cubes, flat colours or default UI as a final result.
* Look at your pictures like an art director who did not make them: name the three worst things, fix them, look again. Stop when the remaining faults are small, not when the first version exists. But never let one asset eat the time of ten
  others: get all of them to good, then make the important ones great.
* Write code that a colleague would enjoy reading: small files, typed, documented where the reason is not obvious.

## Reporting
* Keep `docs/handoff/<n>_<name>.md` up to date as you go: a *Status* section (done, in progress, next, known faults), public API, how to rebuild assets, how it was tested. It is also your own memory when your context gets shortened.
* At each milestone: commit, then `SendMessage` to `main` with a short summary (commit hash, what works, how you checked it, what is missing) and **go on with the next milestone without waiting for an answer**. Finish your turn only
  when M2 is complete and checked, or when you are truly blocked. Your final message is your report.
