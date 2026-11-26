# Writing the script

## script.json

```json
{
 "voice": "am_fenrir", "speed": 1.0,
 "pauses": {"first": 1.0, "lead": 0.5, "gap": 0.9, "tail": 1.1, "last": 2.5},
 "facts": [{"value": "220", "unit": "kg", "what": "cover + element", "source": "Part 2, p. 145"}],
 "shots": [
  {"id": "s08", "title": "Remove the cover and element", "scene": "lift", "lines": [
   {"text": "The cover and element weigh 220 kilograms, so use a lifting device."},
   {"text": "Lift in one continuous movement.", "hold": 2.0},
   {"text": "Spray at 60 to 80 °C.", "say": "Spray at sixty to eighty degrees."}]}
 ]
}
```

- **shot**: one picture idea, one scene in the figure. `title` is the chapter (several shots may share a title; a new title
  starts a new chapter chip and a YouTube chapter). `scene` names the figure's scene function and must be unique.
- **line**: one caption, one spoken sentence or two. `text` is shown, `say` is spoken (write numbers, units and symbols out:
  "pee aitch two to three", "sixty degrees", "twenty micrometres"). `hold` adds seconds after the line where the picture
  needs time (a lift, a reassembly).
- **facts**: every number in any `text` must be listed with its source; `check_script.py` enforces it.

## Structure that works

- 3-6 minutes, 12-20 shots, 2-4 lines per shot, lines under about 110 characters (captions wrap to two lines; 150 max).
- Open with **why**: what the machine does or why the job is done (interval, symptoms that call for it), in 15-25 s.
- Then **the parts** you will name later (an exploded view with labels), then the procedure or the working cycle, then a
  **recap** and "always follow your own ship's manual" at the end.
- Procedures: one action per sentence, imperative ("Remove the cover bolts."), in the source's order. Group steps by the
  source's own headings (they make good chapter titles).
- Put cautions where they apply, said once, plainly ("If it sticks, tap lightly with a wooden hammer.").
- Things the source does not give stay out of the narration (no invented torques, clearances, intervals). If a step that
  viewers expect is missing, the plan says so; mention it on screen only if the user wants that.
- Good-practice steps that are not in the source (e.g. a final leak test) are marked as such in the plan and kept only if the
  user agrees.

## Drills and emergency procedures

- Order: alarm and signal, muster (where, what to bring and wear), roll call and reporting, the actions by role, the
  equipment in use, stand-down and debrief, and recording the drill.
- Name roles, not people ("the boat commander", "the fire team leader"); say "as your muster list assigns" where duties vary
  by ship.
- Keep alarm signals, times and frequencies exactly as the source gives them (and in `facts`).
- A drill video must never suggest skipping a check to save time; where the source says "verify", the video shows it.

## Style

- Plain, spoken English, short sentences, present tense, second person. No marketing words.
- Use the source's part names, simplified only where needed ("shaft support" for "bottom shaft support").
- No tag numbers in the narration unless the audience needs them; a tag can appear on a label instead.
- Read the script aloud in your head: anything awkward to say needs a `say`.

## Before checkpoint 1

Run `check_script.py <project>` (numbers sourced, banned words, caption length, unique scenes). Show the user the script as
readable text, shot by shot, with the gaps list from PLAN.md, and ask for approval or changes.
