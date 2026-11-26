# Intake questions

Ask these in one AskUserQuestion call (at most 4 questions; put the recommended option first and mark it "(Recommended)").
Skip any question the user's message already answers. Every question must stand on its own: the user may see only the dialog.

## Always ask

1. **What exactly should the video cover?** Offer the 2-4 most useful scopes for the topic, e.g. for a purifier:
   "How it works (operation)", "Yearly overhaul (maintenance)", "Troubleshooting a common alarm"; for a drill:
   "The whole drill, alarm to debrief", "One role in the drill (e.g. boat crew)", "Equipment used in the drill". A video that
   covers one job well beats one that covers everything.
2. **Format.** "Long-form 16:9, 3-6 min (Recommended)", "Short 9:16, under 60 s", "Both from one build".
3. **Brand names.** "Leave out maker and product names (Recommended)" or "Keep the real names". If left out, add the maker,
   product and model names found in the source to `banned_words` in project.json.
4. **Where is the manual?** Only if step 2's search has not found one yet: "Search my computer (Recommended)",
   "I'll give the path", "No manual: use my procedure document", "No manual: research official sources".

## Ask when relevant

- **Audience**: cadets/new engineers, experienced engineers, new crew, all hands, general public. It sets the depth and
  vocabulary.
- **For drills**: which ship type and equipment (e.g. davit-launched lifeboat or free-fall; fixed CO2 or foam system), and
  whether the video should follow their own muster list and drill plan (recommended) or stay generic.
- **Voice**: default Kokoro `am_fenrir` (deep male, US). Others: `af_heart`, `af_bella` (female, US), `bm_george`,
  `bf_emma` (UK). Offer a 10-second sample before the full narration if the user cares.
- **Pronunciation** of abbreviations the script uses (U-V, D-N-A, p-H, BWTS): spelled out or said as a word.
- **Music**: none by default (narration only); background music must be the user's own or licensed.
- **Channel look** if they have earlier videos: same colours, title chip and caption style.

## Questions that come later (do not ask them up front)

- After the source is read: which gaps or conflicts to handle how (e.g. "the manual gives no torque: leave it out or use the
  maker's general table?").
- At checkpoint 1: script approval. At checkpoint 2: stills approval.
- At delivery: changes, and whether to prepare the YouTube text. Uploading is always a separate, explicit yes.
