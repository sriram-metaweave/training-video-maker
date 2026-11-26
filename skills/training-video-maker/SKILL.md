---
name: training-video-maker
description: Makes narrated, isometric training and explainer videos (YouTube or Shorts) from a manual, a procedure or drill instructions - how a machine works, a maintenance or overhaul job, an emergency drill (fire, abandon ship, man overboard, enclosed space rescue), a safety procedure or a routine operation. Finds the source on the user's computer (converted markdown first, then PDF, with the cost of converting shown before anything is spent), asks for their own procedure or researches official sources with citations when there is no manual, extracts every fact with its page, writes a sourced script, voices it with a free local voice, draws the equipment and crew as clean isometric line art, records, captions and assembles the video. Use this whenever someone wants a video, animation, explainer, Short or training clip about equipment, a job, a drill or a procedure, even if they only say "make a video on how X works", "make a drill training video" or "turn this manual into a video" and give no file path.
---

# Training video maker

Turns a manual, a procedure or drill instructions into a narrated isometric video: the equipment (and, for drills, the crew)
drawn as clean ink-and-colour line art, parts and people that move as the narrator speaks, labels, captions, chapters and
subtitles. Typical subjects: how a machine works, a maintenance or overhaul job, an emergency drill (fire, abandon ship, man
overboard, enclosed space rescue), a safety procedure, a routine operation. Two finished examples were made this way: how a
UV ballast water treatment system works (4 min) and the yearly overhaul of its self-cleaning filter (4 min).

The video teaches people how real equipment works and how to act safely, so **every fact must come from a source the
user can check** and the sequence of a procedure must be exactly the source's sequence. A wrong step in a maintenance video
can hurt someone. When the source is silent or contradicts itself, say so in the plan and in the video; never fill the gap.

## Paths

- Scripts: `${CLAUDE_SKILL_DIR}/scripts/` (run them; do not read them unless something breaks).
- Data that survives updates (voice model, Python env, saved manual folders): `${CLAUDE_PLUGIN_DATA}`. Prefix every script
  command with `MEX_HOME="${CLAUDE_PLUGIN_DATA}"`. If `${CLAUDE_PLUGIN_DATA}` is empty (skill used outside a plugin), leave
  MEX_HOME unset; the scripts then use `~/.training-video-maker`.
- Python: plain `python3` for `setup_check.py`; everything else runs with the env's Python,
  `"${CLAUDE_PLUGIN_DATA}/venv/bin/python"` (Windows: `venv\Scripts\python.exe`), which `setup_check.py` prints.
- Projects: one folder per video, by default `./videos/<slug>/` in the user's working folder.

## Workflow

Work through these steps in order. The two checkpoints (script, stills) exist because rework after recording costs the most.

### 0. Check the machine

Run `MEX_HOME="${CLAUDE_PLUGIN_DATA}" python3 ${CLAUDE_SKILL_DIR}/scripts/setup_check.py`.
If it says NOT READY, tell the user exactly what is missing. ffmpeg, Node 18+ and Chrome are theirs to install (the
script prints the command). For the voice and PDF tools, ask before running `setup_check.py --install`: it downloads
about 360 MB (the free Kokoro voice model and Python packages) into the plugin's data folder. Nothing else is installed.

### 1. Intake: ask before making anything

Read [references/intake.md](references/intake.md) and ask its questions in one batch (AskUserQuestion, at most 4 questions,
recommended option first). Do not guess the topic scope, format, audience or whether brand names may appear. Users rarely give
a path to their manual; that is expected, and step 2 handles it.

### 2. Find the source

Read [references/sources.md](references/sources.md). In short:
1. Search for a converted (markdown) manual first, then PDFs:
   `MEX_HOME="${CLAUDE_PLUGIN_DATA}" python3 ${CLAUDE_SKILL_DIR}/scripts/find_manuals.py "<machine>" "<synonym>" ...`
   It searches saved folders, the working folder, ~/Manuals, Documents, Downloads and Desktop. If nothing fits, ask the
   user where their manuals are (offer to remember the folder with `--remember`).
2. Only a PDF? Run `pdf_convert.py info`, then offer the choice with real numbers before converting anything: free local
   conversion (text layer + page images, $0) or paid vision conversion (live price and an estimate for the page count, via
   the user's OpenRouter key). Converting only the relevant pages is usually enough and much cheaper.
3. No manual at all (most drills, e.g. lifeboat launching or a fire drill): ask for the user's own procedure, muster list or
   drill plan first; only if they have none, research
   official sources on the web, cite each step, and get the source list approved.

### 3. Read and collect facts

Grep the markdown pages, read only the relevant ones (and the page before and after when a procedure continues), and look at
the page images for drawings, dimensions, exploded views and photos. Check every safety-critical value (pressure,
temperature, weight, torque, tag numbers) against the page image: the markdown is a machine transcription and can be wrong.
Write the plan in the project's `PLAN.md`: sources with pages, the facts list, and **gaps and conflicts** in the source
(missing torque values, two different valve lists, steps the text skips) with how the video handles each.

Create the project first: `python3 ${CLAUDE_SKILL_DIR}/scripts/new_project.py ./videos "<slug>" "<Video title>"`.

### 4. Script (checkpoint 1)

Read [references/script.md](references/script.md). Write `script.json` (shots, lines, `say` for anything read aloud
differently, and `facts` with a source for every number). Run
`python3 ${CLAUDE_SKILL_DIR}/scripts/check_script.py <project>` until it prints `script OK`.
Show the user the script as plain text (one shot per line) with the gaps list, and wait for approval or changes.

### 5. Voice

`MEX_HOME="${CLAUDE_PLUGIN_DATA}" "<venv python>" ${CLAUDE_SKILL_DIR}/scripts/narrate.py <project>` writes the audio and
`timeline.json`. The narration sets the clock: each picture is timed to its sentence.

### 6. Draw the machine (checkpoint 2)

Read [references/figure.md](references/figure.md) before drawing. Build the figure in `figure/figure.html` from the source's
drawings (proportions measured on the drawing, part names from its legend), one scene per shot. Write the machine's own
order-of-operations checks into `tests/figure.test.mjs` before drawing the scenes. Build and test:
`python3 ${CLAUDE_SKILL_DIR}/scripts/build_figure.py <project>` then
`MEX_SCRIPTS=${CLAUDE_SKILL_DIR}/scripts node --test <project>/tests/figure.test.mjs`.
Render stills of every scene (see figure.md), look at them yourself, fix what is wrong, then show the user a contact sheet
and wait for approval. Rendering the full video takes minutes, so a complete draft is fine once the stills are approved.

### 7. Record, assemble, verify

Read [references/production.md](references/production.md): `make_shots.py`, `record.mjs`, `assemble.py`, then the checks
(duration, loudness about -16 LUFS, no frozen picture, no long silence, frames sampled and looked at). Report what you checked
and what you did not (for example, you did not watch it end to end).

### 8. Deliver

Open the video for the user. List flaws you noticed and questions about anything inferred from the source. Offer the
YouTube title, description, chapters and tags from [references/publish.md](references/publish.md). Never upload or publish
anything without the user's explicit approval.

## Standing rules

- **Facts only from sources**, each listed with its page or URL. Numbers on screen or spoken must be in `facts`.
- **Same order as the source** for any procedure, including safety steps (make safe before opening; isolate, lock, verify).
- **Brand names**: ask once in intake. Many channels leave out maker and product names entirely; then keep them out of the
  narration, captions, drawings, titles and tags (`banned_words` in project.json enforces it).
- **Straight lines stay straight.** The drawing engine has no hand-drawn wobble; curves only where the real part curves.
- **Spend nothing without consent**: paid PDF conversion, large downloads, uploads.
- **Ask, don't assume** when a choice belongs to the user (format, length, voice, what to leave out).
- The user's personal details never go into requests to outside services.
