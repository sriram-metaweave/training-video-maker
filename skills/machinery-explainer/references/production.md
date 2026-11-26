# Record, assemble, verify

Commands (run in order; `<project>` is the video folder, `$S` is `${CLAUDE_SKILL_DIR}/scripts`, prefix with
`MEX_HOME="${CLAUDE_PLUGIN_DATA}"`):

```bash
python3 $S/build_figure.py <project>                       # inline engine + timeline -> figure/build.html
MEX_SCRIPTS=$S node --test <project>/tests/figure.test.mjs # all green before recording
python3 $S/make_shots.py <project>                         # timeline -> shots.json
node $S/record.mjs <project> 6                             # frames -> rec/<shot>/ (6 parallel workers)
"<venv python>" $S/assemble.py <project>                   # -> out/<slug>.mp4, .srt, chapters.txt
```

Recording runs about 7,000 frames in 10-15 minutes on a laptop; run it in the background and wait for it to finish.
It is resumable: shots whose frames and settings are unchanged are kept, so after fixing one scene only that shot is redone.
`rec/` is large (about 1 GB per 4 minutes); it can be deleted after the video is final, with the user's OK.

## Verify before telling the user it is done

```bash
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of compact out/<slug>.mp4
ffmpeg -hide_banner -nostats -i out/<slug>.mp4 -af ebur128 -vn -f null - 2>&1 | grep " I:"        # about -16 LUFS
ffmpeg -hide_banner -nostats -i out/<slug>.mp4 -vf "freezedetect=n=0.0003:d=1.5" -an -f null - 2>&1 | grep freeze_start
ffmpeg -hide_banner -nostats -i out/<slug>.mp4 -af silencedetect=n=-45dB:d=3.5 -vn -f null - 2>&1 | grep silence_duration
```

Then grab frames every 10-15 s (`ffmpeg -ss <t> -i ... -frames:v 1`), put them in a contact sheet and look at them: captions
over important parts, labels covering the machine, parts floating, wrong state for the sentence. Also scan the subtitle file
and chapters for banned words.

Report plainly: what was checked and passed, what was not checked (for example, not watched end to end), the flaws you
noticed. Then open the video (`open` on macOS, `xdg-open` on Linux, `start` on Windows).

## Shorts (9:16)

Set `"size": [1080, 1920]` in project.json before building; give the figure's cameras a narrower width and keep labels in
the middle 80 % of the frame; 45-58 s of narration, 6-9 shots. The assembly adapts the caption size.

## When something goes wrong

- Recording stalls with all frames written: `record.mjs` exits on its own; if an old run hangs, stop it and run again
  (finished shots are kept).
- A page error during recording names the shot; render that scene's stills to find it.
- "NaN" in a test but the picture looks fine: make sure the check reads `#art` (the drawing), not the whole page; the paper
  texture's image data can contain those letters.
