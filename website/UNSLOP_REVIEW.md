# Unslop review

Method: the Unslop signs list and passes by Damir Sokolovsky (CC BY 4.0, commit 620163e), applied to the built site in `website/dist/`. Credit also in `THIRD_PARTY_NOTICES.md`.

## What was looked at

Three images were opened, the limit for this stage:

1. QA run 1, `desktop-home.png`, top 2,300 px (first screen, both halves, start of the bench).
2. QA run 1, `phone-text-250.png`, tiled into 12 columns on one sheet.
3. QA run 3, `phone-text-250.png` and `tablet-text-200.png`, tiled together on one sheet.

The final QA run 4 screenshots were not reopened. They were checked in code instead: no repeated row blocks in either enlarged-text capture, page heights 15,588 px (phone, 250% text) and 9,263 px (tablet, 200% text), and the QA overflow and narrow-column checks pass at both sizes. The desktop bench and chart were seen only inside the tiled enlarged-text sheets, not at desktop width; the dark scheme was checked by axe only.

## Direction

- Product: a study page that puts one paper's knowledge-tracing result and one new training-size measurement side by side, with the evidence behind each number.
- Character: exact, schoolroom-plain, quietly graded.
- World: the optical answer sheet of the TOEIC test that EdNet KT3 students were preparing for: white form paper, faded dropout-red print, graphite marks.
- Moment: the gain chart, a ruled scale with graphite marks and pencil-stroke intervals.
- Signature: the answer bubble, filled in graphite for the visitor's choice and for the top-scoring model in a setting.

## Signs found and fixes

| Group | Sign and where | Fix |
|---|---|---|
| Surfaces and color | Every panel border in dropout red (hero strip, both halves, three bench panels, chart, disclosures), so the accent was everywhere | Panel and disclosure borders are now graphite hairlines at 10%; the red prints only bubbles, score rows and chart rules |
| Surfaces and color | Accent ink on the three hero lead-in labels ("The paper", "Our study", "Control") | Graphite at weight 600, run into the sentence |
| Spacing | The shorter half card stretched to the taller one's height, leaving an empty white area at its foot | Halves align to the top and keep their own heights |
| Type | Body hyphenation split short words ("an-swer", "sys-tems", "pre-paring") | `hyphenate-limit-chars: 10 4 4`, so only long words break |
| Copy | One-sentence caption under the saved setting ended with a period | Period removed; paragraphs keep theirs |
| Components | Chart value label for compact at 1,000 students sat on the paper's dashed rule | Value labels moved to the left end of each interval |
| Layout at 250% text | Full page 33,296 px tall; the capture repeated from 16,414 px, so the bottom half never showed | Copy shortened in the hero, both halves, the evidence sheet and the compare panel, `figure` margins removed, a container query for lines of about 16 characters (tighter leading, smaller heading steps), label and value rows that wrap instead of stacking; now 15,588 px with no repeats |
| Layout at 250% text | Saved-strip model names squeezed to three letters a line ("Be st- LR"), a bubble alone on its line | Rows are wrapping flex lines, so the figure moves below the name when the line is too short (set in code; this final layout was not reopened as an image) |

Checked and not found: purple or hue gradients, gradient text, glows, emoji, sparkle icons, badges, uppercase tracked labels, weights above 600, italic emphasis, exclamation marks, hype words, looping or bouncy motion, animated layout properties. Motion is the user-started four-step walk-through only.

## Template check

Swapping in another product's name would not fit: the radio bubbles, the dropout red and the TOEIC source belong to this dataset, and every figure is one of this study's claims.

## Not done

No generated image (the page needs none) and no story video.
