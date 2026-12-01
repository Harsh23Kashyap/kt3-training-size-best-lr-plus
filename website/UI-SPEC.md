# UI spec: does the Best-LR+ gain hold with fewer training students?

## Audience and job

Readers are a knowledge-tracing researcher (the paper's authors or a reviewer) and an admissions reader who knows machine learning but not this paper. In under a minute the page must answer three things: what the paper showed, what this study changed (training size), and what came out. Then a visitor picks a setting, reads its evidence, compares it with another setting and downloads a case sheet that a bundled checker accepts.

## Direction

- Product: an independent study page that puts one paper's result and one new measurement side by side, with the evidence for each number one click away.
- Character: exact, schoolroom-plain, quietly graded.
- World: EdNet KT3 comes from students preparing for the TOEIC English test (the paper's Table 2), so the page borrows the optical answer sheet: white form paper, rules and bubbles printed in a faded dropout red that a scanner ignores, and marks made in graphite pencil.
- Moment: the gain chart, drawn as a ruled answer-sheet scale with graphite marks and pencil-stroke intervals.
- Signature: the answer bubble. Every choice the visitor marks (the setting list and the compare picker are radio groups) is a dropout-red printed bubble that fills with graphite when chosen, and in each setting's evidence sheet the model with the highest test AUC gets the filled bubble. It appears nowhere else.

## Type pairing

System stacks only, no downloaded fonts.

- Headings and labels: Avenir Next Condensed, weight 500 and 600, sentence case (fallback Avenir Next, Helvetica Neue, sans-serif). Condensed type is what exam-form section heads use.
- Text: PT Serif 400 at 17px with line height 1.6, 16px and 1.5 under 40rem (fallback Georgia, serif).
- Figures, counts and evidence pointers: PT Mono with tabular figures (fallback Menlo, monospace).
- Scale steps (1.25 ratio): 13, 14, 16, 17 (body), 20, 25, 32, 40. No weight above 600, no italic for emphasis, no uppercase tracked labels.

## Palette with contrast

Measured with `python3 -m prt contrast website/palette.json` (all 25 pairs pass):

| Role | Light | Dark | Lowest ratio |
|---|---|---|---|
| Page | paper #fbfaf6 | board #1c1c1f | |
| Sheet (raised panel) | #ffffff | #26262a | |
| Primary text, graphite | #2a2a2e | #ecebe6 | 12.63 |
| Secondary text | #4b4c53 | #c6c5bf | 8.18 |
| Muted text | #5f6068 | #a9a8a2 | 5.98 |
| Ink text (dark dropout red, rare labels) | #8a3e3b | #e8b4b0 | 7.10 |
| Dropout rules and bubbles, the registry accent | #b47674 | #c98e8b | 3.48 (ui) |
| Graphite marks and focus ring | #2a2a2e | #ecebe6 | 12.63 (ui) |

The dropout red is never used for body text; at 3.48 it passes only the 3:1 line and control threshold. Hairline borders are graphite at 10% opacity. No gradients, glows or coloured shadows.

## Spacing

4px grid with the steps 4, 8, 12, 16, 24, 32, 48. Sheet padding 24 (12 under 40rem, 8 when a line holds only about 16 characters, as at 250% text on a phone), gap inside a group 8 to 12, between groups 24, between sections 48. Controls are at least 44px tall.

## Layout archetype

Answer-sheet split.

```
+-----------------------------------------------------------+
| question (h1)                    | saved setting strip    |
| paper result, our finding,       | 1,000 students: three  |
| control, one action              | model rows + bubbles   |
+-----------------------------------------------------------+
| The paper: full EdNet KT3        | Our study: 1,000 and   |
| (method, Table 5, our replay)    | 8,000 training students|
+-----------------------------------------------------------+
| Setting bench: setting list | evidence sheet | compare    |
| step-through + export                                     |
| one chart: gain over Best-LR with 95% intervals           |
+-----------------------------------------------------------+
| closed disclosures: application, extension, reproduction, |
| methods and limits, evidence, sources and licenses        |
+-----------------------------------------------------------+
```

Columns stack into one at 60rem and at 200% and 250% text; label and value facts use `.pair-list`, cards use `.stack-grid`, the chart sits in a named scroll region.

## Signature visualisation

One measured chart: gain of Best-LR+ over Best-LR in AUC points at 1,000 and 8,000 training students, for full Best-LR+ (filled graphite mark) and compact Best-LR+ (open graphite ring), each with its 95% interval drawn as a pencil stroke, on a ruled scale printed in dropout red. The paper's full-data gap (1.71, Table 5) is a dashed dropout-red rule with its own label, so the reader sees it is a different setup and not a third training size. Every value comes from claims.json; axis ticks are listed in claims-allow.txt as structural.

## Control states

- Setting and compare radios: empty printed bubble (idle), graphite ring on hover where hover exists, 3px graphite focus ring offset 2px, graphite-filled bubble when checked. Labels are the whole hit area (44px tall).
- Buttons (Play, Pause, Reset, Download case sheet, Retry): graphite fill with white text for the primary export, outlined sheet buttons for the rest; hover moves the outlined ones to the paper colour, press scales to 98%. No control is ever disabled.
- Loading: status line with `aria-busy="true"`; error: explained message plus Retry.
- Step-through: the step caption is a live region; the active chart mark gets a graphite outline ring.

## Motion

Only the step-through moves: user-started, four steps, 1.6 s apart, pausable, stops when the tab is hidden, and under reduced motion the Play button is hidden and all four step captions are listed statically. Transitions are colour and opacity only, 120 ms ease-out. No entrance animation.

## Copy tone

Plain declarative sentences, every number with its denominator or setting, headings that name their own setting ("At 1,000 training students", "The paper, full EdNet KT3"). No exclamation marks, no hype, no em or en dashes, sentence case, no trailing periods on labels or buttons. The paper's half and our half never share a heading.

## Scope notes

The /ui skill's floating toolbar, editor modal and code copy buttons are for its single-file HTML themes; this site follows the package standard's static Vite build instead, so they are not added. Its spacing scale, type ratio, banned-palette rule and self-check (focus visible, no clipped content, reading measure under 75ch) do apply.

## References used and the decision each informed

1. Unslop signs list (Damir Sokolovsky, CC BY 4.0, commit 620163e): one accent used rarely, sentence-case labels, weights 400 to 600, one main chart with neutral steps; it set the rule that the dropout red only prints the form and never highlights text.
2. /ui skill, design thinking and type scale: the 1.25 type ratio, the 8/16/24/32/48 spacing steps and the instruction to avoid the cream-serif-terracotta default, which is why the paper is white and the red is faded rather than terracotta.
3. Optical answer sheets in general (no particular sheet copied): dropout ink for printed rules, graphite for marks and filled bubbles for chosen answers; this became the radio-button bubble and the two-colour chart.
4. The paper's Table 5 (AUC by model on EdNet KT3): the evidence sheet keeps its order, Best-LR then Best-LR+, with our compact variant added below.
5. The site starter's base.css: `.pair-list` and `.stack-grid` decide how the evidence sheet and the two halves stack at 200% and 250% text.
