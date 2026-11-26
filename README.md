# Machinery explainer videos (Claude Code plugin)

Ask Claude for a video about a machine or a job, and it makes a narrated isometric explainer from the equipment's manual:

> make a video on how our purifier works
> I need a short on the yearly overhaul of the ballast water filter
> make a training video on lifeboat launching

What the skill does:
1. Asks what the video should cover, the format (long-form or Short), and whether brand names may appear.
2. Finds the manual on your computer: converted (markdown) manuals first, then PDFs. If only a PDF exists, it shows you the
   options with their cost before spending anything: a free local conversion, or a paid vision conversion through your
   own OpenRouter key with a live price estimate. With no manual (for example lifeboat launching) it asks for your
   procedure, or researches official sources and cites them.
3. Collects every fact with its page, lists gaps and contradictions in the source, and writes a script you approve.
4. Voices it with a free local voice (Kokoro-82M), draws the machine as clean isometric line art from the manual's
   drawings, shows you stills to approve, records, captions and assembles the video, and checks it.
5. Gives you the video, subtitles (.srt), YouTube chapters and a draft description. It never uploads anything.

## Install

```
/plugin marketplace add <github-user>/machinery-explainer
/plugin install machinery-explainer@machinery-explainer
```

The first time, the skill checks your machine. You need ffmpeg, Node.js 18+ and Google Chrome (it tells you how to install
what is missing). With your OK it downloads the voice model and Python tools (about 360 MB) into the plugin's data folder.

## Where your manuals should be

Anywhere; the skill searches your working folder, ~/Manuals, Documents, Downloads and Desktop, and asks you otherwise (it can
remember the folder). Converted manuals use this layout (the skill's converter writes it):

```
<folder>/markdown/<doc_id>/page_0001.md
<folder>/markdown/<doc_id>/images/page_0001.png
```

## Costs

Everything runs locally and free, except the optional paid PDF conversion through OpenRouter, which is only run after you
see the estimate and agree to it, with a spending ceiling.

## Develop

```
python3 -m unittest discover -s tests            # script tests (needs PyMuPDF)
claude plugin validate .
claude --plugin-dir .                           # try it without installing
```

## License

MIT (see THIRD_PARTY_NOTICES.md for the drawing engine and the voice model).
