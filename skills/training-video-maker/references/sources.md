# Finding and reading the source

## Contents
1. Search order
2. A converted (markdown) manual
3. Only a PDF: show the cost, let the user choose
4. No manual
5. Reading for facts

## 1. Search order

1. Converted manual (markdown pages + page images): fastest, cheapest, and the page images hold the drawings.
2. PDF on the user's computer: convert first (free or paid, the user decides), or the relevant pages only.
3. The user's own procedure document (company SMS procedure, checklist, training notes). For drills: the muster list, the
   ship's training manual, the drill plan or checklist, and the equipment maker's operating instructions.
4. Official sources on the web, cited (last resort for manuals; normal for regulations and generic procedures).

Run `find_manuals.py` with the machine name plus synonyms and maker/model words the user gave
(e.g. `"purifier" "separator" "centrifuge"`). Add `--deep` to also match PDF text (slower). Results list markdown manuals
first, with the pages that contain the keywords, then PDFs (marked if already converted).

If nothing relevant is found: say which folders were searched and ask where the manuals are. Offer to remember the folder
(`find_manuals.py --remember <folder>`), so the next video finds it without asking.

Never read a whole PDF into the conversation: a 300-page manual floods the context. Search, then read pages.

## 2. A converted manual

Layout: `<folder>/markdown/<doc_id>/page_NNNN.md` and `<folder>/markdown/<doc_id>/images/page_NNNN.png`
(a manual may be split into several parts, each its own `<doc_id>`; search all parts).

- Grep: `grep -rliE "term|synonym" "<folder>/markdown" --include="page_*.md"`. Search several terms: part names, tag
  numbers, the section title, "maintenance", "service", "overhaul", "inspect", "spare", "torque", "lifting", "safety".
- Read only the relevant `page_NNNN.md` files, plus the page before and after when a procedure runs on.
- Look at page images (Read the png) for drawings, exploded views, section drawings, dimension drawings, photos.
- Check safety-critical numbers against the page image; the markdown can misread them.
- Before saying "the manual does not cover this", grep every part with synonyms and say what was searched.
- Typical places worth checking: maintenance schedule, spare parts list (quantities, kits), the service chapter, the
  troubleshooting/alarm list (symptoms that motivate the job), general safety and isolation instructions, technical data
  (weights, volumes, dimensions).

## 3. Only a PDF: show the cost, let the user choose

1. `python3 pdf_convert.py info <pdf>`: page count, pages with a text layer, pages with drawings.
2. If the paid option is of interest: `pdf_convert.py models --top 10` shows live OpenRouter vision prices (no key needed) and
   `pdf_convert.py estimate <pdf> --model <id> [--pages 120-160]` gives the expected cost.
3. Ask with real numbers, e.g.:
   - "Free local conversion of pages 120-160 (Recommended): $0, about 1 min. Text inside drawings is not transcribed, but
     every page image is saved, so I can still read the drawings."
   - "Paid vision conversion of pages 120-160 with google/gemini-2.5-flash-lite: about $0.02 (range $0.01-0.03), needs your
     OpenRouter API key. Better for scanned pages and tables."
   - "Paid conversion of the whole manual (312 pages): about $0.15."
   A text layer of 0 pages means a scanned PDF: the free option then gives images only (still readable page by page).
4. Free: `pdf_convert.py free <pdf> --pages 120-160`. Paid: only after a clear yes, with the agreed ceiling:
   `pdf_convert.py paid <pdf> --model <id> --pages 120-160 --i-accept-cost <USD>`. The key comes from the user's
   environment (OPENROUTER_API_KEY); never ask them to paste it into the chat and never print it.
5. Output lands next to the PDF in `<name>_md/`, in the same layout as above, so section 2 applies.

Which pages to convert: use `info` (drawing pages) and the PDF's own table of contents (`pdf_convert.py free --pages 1-8` is
cheap and shows it), then convert the chapters the video needs.

## 4. No manual

Ask first whether they have their own procedure (company procedure, checklist, training material). If they do, use it
as the source and cite it like a manual.

If they have none and agree to web research:
- Drills: SOLAS chapter III (musters and drills, the training manual), the LSA Code for the equipment, the FSS Code for
  fire-fighting systems, and the IMO guidance on enclosed space entry and rescue; the ship's own muster list decides who
  does what, so a generic video should say "as your muster list assigns" rather than inventing roles.
- Prefer primary and official sources: IMO conventions and codes (SOLAS, LSA Code, MARPOL), flag-state and class
  guidance, maker publications, national maritime authorities, recognised training bodies. Avoid forums and content farms.
- Read the pages (fetch them), do not answer from memory; record URL, title, publisher and date for each fact.
- Where sources differ (e.g. davit types, release gear), say so and either pick one equipment type with the user or keep the
  video generic and tell viewers to follow their own ship's instructions.
- Show the user the source list and the step list before writing the script.

## 5. Reading for facts

Keep a facts list as you read (it becomes `facts` in script.json): value, unit, what it is, source page. Also note:
- sequence of steps exactly as written, including the order of safety steps;
- part names and numbers from the legend (they become labels);
- proportions from the drawings (they become the model);
- **gaps and conflicts**: values not given, steps implied but not written, two pages that disagree, typos in tag numbers.
  Put each in PLAN.md with how the video handles it (leave out, generic wording, ask the user). Photos often settle what
  the text leaves open (e.g. what is already removed at a given step); say when something is inferred from a photo.
