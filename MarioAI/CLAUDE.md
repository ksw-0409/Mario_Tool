# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

The Mario AI Framework: a Java reimplementation of Infinite Mario Bros used for AI research in two tracks:
- **Planning track**: agents that play a given level in real time via a forward model.
- **Level generation track**: generators that procedurally produce playable levels.

There is no build tool (no Maven/Gradle/Ant config) — this is a plain Java Swing project compiled/run directly with `javac`/`java`.

## Commands

Compile into `out/`, then **run from the project root** (all default paths such as `levels/experiment` and `experiments/experiment` are relative to the root):

```
# Windows (PowerShell), from the project root
javac -encoding UTF-8 -d out (Get-ChildItem src -Recurse -Filter *.java | ForEach-Object { $_.FullName })
java -cp out experiment.ExperimentRunner --help

# Bash, from the project root
javac -encoding UTF-8 -d out $(find src -name "*.java")
java -cp out experiment.ExperimentRunner --help
```

- `experiment.ExperimentRunner` (`src/experiment/`): **dynamic validation** of maps — headless batch play of every map in a level folder by a set of agents, writing clear rates to `results_detail.csv` / `results_summary.csv`. Used to measure clear rates of maps produced by the Sturgeon map generator (`C:\Myproject\ai_sturgeon`, `.lvl` output). With no options it reproduces the earlier experiment (`levels/experiment/{easy,medium,hard}`, 4 agents, 1 trial, 60 s, small Mario, output to `experiments/experiment`). Usage and measured per-agent clear rates: `experiments/README.md`.
  - `AgentCatalog`: every agent under `src/agents` by short id (weak agents are kept on purpose for difficulty-graded experiments). Add new agents here.
  - `LevelCorpus`: finds `.txt`/`.lvl` maps (tier subfolders, a flat folder, or one file), sorts by the number in the file name, converts VGLC `{`/`}` to engine `M`/`F`.
  - `ResultCsvWriter` + `TrialRecord`: CSV output. Keep the CSV format stable; earlier results are compared against it.
  - `ResultGraphWriter`: three separate PNG bar charts per run (success rate, completion "클리어율", clear time), agents on the x axis, one bar per tier. Plain Java2D, no libraries. `main` redraws them from an existing `results_detail.csv`.
- `PlayLevel.java`: watch one map with visuals: `java -cp out PlayLevel [map file] [agentId|human] [seconds]` (default `levels/experiment/easy/1.txt`, `robinBaumgarten`, 20 s). `human` = keyboard: arrows, `A` run, `S` jump.
- `GenerateLevel.java`: generates a level with a framework generator (`levelGenerators.notch` by default) and plays it with `robinBaumgarten`.
- `src/agents/**` and `src/engine/**` are unmodified upstream Mario AI Framework code. Do not edit them: earlier results depend on their behavior.
- There is no test suite or linter. To check that a change keeps behavior, run the runner on a few maps before and after: `trondEllingsen`, `andySloane`, `michal` are deterministic (rows must match exactly); `robinBaumgarten` is time-budgeted, so only its clear time and jump count vary run to run.

## Architecture

### `src/engine/core` — the game engine (framework internals; agents/generators should not need to modify this)
- `MarioGame`: top-level orchestrator. `playGame(...)` / `runGame(...)` methods set up the JFrame/render loop (or run headless without visuals) and drive the tick loop, enforcing a per-tick time budget (`maxTime` = 40ms, `graceTime` = 10ms) on agent decisions.
- `MarioWorld`: the real, mutable simulation state (physics, sprites, level, camera, events). Agents never see this directly.
- `MarioForwardModel`: the **only** view of the world exposed to agents/generators. It wraps a *cloned* `MarioWorld` so agents can call `advance(actions)` to simulate forward without affecting the real game (used for planning/tree-search agents like `robinBaumgarten`). Exposes observation grids (`getScreen*Observation`, `getMario*Observation`) at three detail levels (0 = full detail, 1 = simplified/grouped, 2 = binary), plus stats (kills by type, coins, mushrooms, completion %, etc.).
- `MarioLevelModel`: level representation/authoring API — defines the level text format (see Level format below) and helpers used by level generators to build/query a level buffer before serializing it to the string format the engine consumes.
- `MarioLevelGenerator` / `MarioAgent`: the two interfaces implementers must satisfy (see below).
- `MarioTimer`: simple deadline helper passed to agents and generators so they self-police their time budget.
- `MarioResult`: post-game statistics object returned by `MarioGame.playGame/runGame` (completion %, kills by cause, items collected, jumps, etc. — see `printResults` in `PlayLevel.java`/`GenerateLevel.java` for the full set of fields).

Supporting packages: `engine/sprites` (Mario, enemies, items — simulation behavior), `engine/effects` (visual-only particle effects), `engine/graphics` (rendering/tilemap/sprite drawing), `engine/helper` (shared enums: `EventType`, `SpriteType`, `TileFeature`, `MarioActions`, `GameStatus`, and `Assets` for sprite sheet loading).

### `src/agents/<agentName>/Agent.java` — planning-track implementations
Each agent package implements `engine.core.MarioAgent`:
- `initialize(MarioForwardModel, MarioTimer)` — one-time setup before the level starts.
- `getActions(MarioForwardModel, MarioTimer)` — called every tick; must return a `boolean[MarioActions.numberOfActions()]` (LEFT, RIGHT, DOWN, SPEED, JUMP) within the timer's budget.
- `getAgentName()`.

Existing agents span a range of approaches worth referencing before adding a new one: `robinBaumgarten` (A* forward-model search, the reference/strongest agent), `spencerSchumann` and `andySloane` (heuristic/rule-based search with hand-rolled physics simulators), `sergeyKarakovskiy`/`sergeyPolikarpov`/`glennHartmann`/`trondEllingsen` (competition entries), `michal` (hand-written state machine: walk/back/jump), `human` (keyboard-driven, implements `KeyAdapter` — `MarioGame` auto-attaches it as a key listener when detected), `random`, `doNothing`.

### `src/levelGenerators/<generatorName>/LevelGenerator.java` — level-generation-track implementations
Each implements `engine.core.MarioLevelGenerator`:
- `getGeneratedLevel(MarioLevelModel model, MarioTimer timer)` — returns the finished level as a `String` in the engine's text format.
- `getGeneratorName()`.

Existing generators: `notch` (the original Markus Persson generation algorithm, used as the default in `GenerateLevel.java`), `benWeber`, `linear`, `random`, `sampler` (samples from the pre-generated level corpus under `levels/`).

### Level text format (`levels/`)
Levels are plain-text tile grids (one row of characters per line, human-readable/editable), compatible with VGLC notation plus extra symbol detail. Key symbols (full list in `levels/README.md`): `M` Mario start, `F` finish line, `X` ground, `#` pyramid block, `S`/`C`/`U`/`L` brick variants, `?`/`@` question blocks, `o` coin, `t`/`T` pipes, `g`/`G`/`k`/`K`/`r`/`R`/`y`/`Y` enemies (goomba/koopa/spiky, capital = winged), `*` bullet bill. Omitting `M`/`F` makes the engine default to start at x=0 / end at level width, on the first ground floor.

The upstream level corpora (`levels/original`, `notch`, `ge`, ...) are **not** in this copy (so `levelGenerators.sampler` has nothing to sample). The only corpus is `levels/experiment/{easy,medium,hard}`: 100 maps each (`N.txt`, VGLC symbols such as `{` `}` `<>` `[]` `E` `Q`), with a `N.png` preview and `N_solvelog.csv` solver log next to each.

Results: `experiments/experiment/` (earlier 4-agent run, the runner's default output), `experiments/dummy_sample/` (fake data, only to preview the graphs), `experiments/archive/` (older runs kept for reference).

## Adding a new agent or generator

Agents: create `src/agents/<yourName>/Agent.java` implementing `MarioAgent`, then add one `Entry` line to `src/experiment/AgentCatalog.java`; it is then usable as `--agents <yourName>` and in `PlayLevel`. Generators: create `src/levelGenerators/<yourName>/LevelGenerator.java` and change the `new levelGenerators.<name>.LevelGenerator()` line in `GenerateLevel.java`.
