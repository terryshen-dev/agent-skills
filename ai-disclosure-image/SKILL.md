---
name: ai-disclosure-images
description: Add visible AI disclosure labels to product, ecommerce, advertising, and marketing images, especially for New York synthetic performer disclosure workflows. Use when a user asks to label images as AI generated, add synthetic performer disclosures, comply with NY AI-generated synthetic performer advertising rules, batch-process listing images, or soften/fade disclosure labels on JPG/PNG assets.
---

# AI Disclosure Images

## Purpose

Use this skill to add consistent, visible AI disclosure text to static image assets. It is tuned for ecommerce/listing images that may be distributed as advertisements in New York and may include AI-generated human performers.

This skill is an operational workflow, not legal advice. If the request depends on current law, verify the latest source text before deciding final disclosure language.

## Quick Workflow

1. Identify the image set and whether each image includes a synthetic performer, AI-generated human, AI lifestyle scene, installation illustration, or only a product/rendering.
2. Exclude sketch-style or black-and-white line-art installation diagrams, even when they include drawn hands or body outlines, unless the user explicitly asks to label illustrations.
3. Exclude product-only installation instruction graphics when they show only products, parts, arrows, toilet tanks, hardware, tools, or finished product photos with no visible human-like performer.
4. For New York synthetic performer ad risk, prefer this label unless the user gives different approved text:

```text
Contains AI-Generated Performer
```

5. Place the label inside the image, preferably bottom-right and close to the lower edge, with enough contrast to be conspicuous but not so strong that it dominates the creative.
6. Preserve originals with the suffix `.original-before-ai-disclosure` before overwriting.
7. Regenerate from the backup when changing text, opacity, placement, or styling so labels are not stacked on top of older labels.
8. Verify final dimensions and visually inspect a contact sheet.

## Legal Reference

Read `references/ny-synthetic-performer.md` when the user mentions New York law, synthetic performers, compliance, legal requirements, ads, or current disclosure obligations.

Core operating summary:

- New York General Business Law section 396-b requires a conspicuous disclosure in an advertisement when a synthetic performer is in the advertisement and the producer/creator has actual knowledge.
- A synthetic performer is a computer-created, reproduced, or modified digital asset using generative AI or a software algorithm that gives the impression of a human performance and is not recognizable as an identifiable natural performer.
- The rule applies to advertisements in any medium or media, with exemptions including audio advertisements, AI used solely for language translation of a human performer, and certain expressive-work promotional materials.
- Penalties described in the bill summary are $1,000 for a first violation and $5,000 for subsequent violations.

## Label Selection

Use `Contains AI-Generated Performer` for ad/listing images with AI-generated people, hands, installers, models, homeowners, seniors, presenters, or other human-like performers.

Do not use the synthetic-performer label for sketch-style installation diagrams, black-and-white line art, technical drawings, or drawn hands/body outlines. Treat those as non-performer illustrations and skip them unless the user explicitly asks for an illustration disclosure.

Do not label product-only installation instruction panels, even if they contain photorealistic product photos, arrows, toilet tanks, internal hardware, tools, or finished product context. A performer requires a visible person, face, body, hand, arm, installer, model, presenter, or other human-like figure. Product hardware alone is not a performer.

Skip examples: toilet handle or tank installation panels showing only parts, arrows, toilet tank interiors, and finished product shots.

Use user-provided wording when supplied, but keep it semantically direct. Avoid vague labels such as only `AI` when compliance or customer transparency is the goal.

For non-New-York or brand-standard workflows, these labels may also be useful:

- `AI-Generated Lifestyle Image` for AI lifestyle scenes without a specific synthetic-performer legal framing.
- `AI-Generated Model` for clearly AI-generated human models.
- `AI-Generated Illustration` for AI-generated installation or education graphics.
- `AI-Generated Content` for generic social/media disclosures.

## Running The Script

Use the bundled script for repeatable edits:

```bash
uv run --with pillow ~/.codex/skills/ai-disclosure-images/scripts/add_ai_disclosure.py \
  "path/to/image1.jpg" "path/to/image2.png" \
  --label "Contains AI-Generated Performer" \
  --background-alpha 120 \
  --text-alpha 160 \
  --font-scale 0.012 \
  --min-font-size 8 \
  --placement bottom-right \
  --margin-scale 0.006 \
  --preview /tmp/ai-disclosure-preview.jpg
```

Important options:

- `--label`: disclosure text. Defaults to `Contains AI-Generated Performer`.
- `--background-alpha`: white backing opacity, 0-255. Use 90-130 for a faded label, 180-220 for a more conspicuous label.
- `--text-alpha`: gray text opacity, 0-255. Use 140-170 for softened labels, 220-255 for stronger labels.
- `--font-scale`: disclosure text size as a fraction of image width. Use `0.012` for the smaller label size preferred in this workflow.
- `--min-font-size`: minimum font size. Use `8` with `--font-scale 0.012` so small images still fit.
- `--source current`: draw on the current file.
- `--source backup`: draw from `.original-before-ai-disclosure` if present, otherwise current file. This is the default and should be used for revisions.
- `--placement bottom-right`: place the mark at the bottom-right corner. This is the preferred default for this workflow.
- `--margin-scale`: margin from the image edge. Use `0.006` when the mark should sit close to the bottom-right edge.
- `--placement auto`: choose a bottom-preferred low-busy region. Use this only when bottom-right would clearly cover important content.
- `--placement bottom-auto`: force the label to the bottom edge while scanning horizontally for the least busy bottom location. Use this when the user explicitly wants the mark at the bottom and wants the script to avoid busier bottom regions.
- `--bottom-margin-scale`: reduce this with `bottom-auto` when the design has blank footer space and the label should sit close to the bottom edge.
- `--preview`: write a contact sheet after processing.

The script overwrites input files and creates one backup per file before the first edit.
It automatically shrinks the disclosure font on small images so the label stays inside the canvas.
It can automatically choose among corners, bottom-biased edge positions, and grid positions using a simple low-detail-region score.

## Visual Standards

Default placement:

- Prefer `--placement bottom-right --margin-scale 0.006` for ecommerce batch work unless the bottom-right corner clearly covers important content.
- Prefer `--font-scale 0.012 --min-font-size 8` for the subtle label size used in this image batch.
- Try to place disclosures at the bottom of the image first.
- Use `--placement bottom-right` when the user explicitly prefers the bottom-right corner.
- Use `--placement auto` for mixed ecommerce batches only when bottom-right is likely to cover existing text, people, or product-critical details.
- Use `--placement bottom-auto` with a smaller `--font-scale` when the user wants the mark at the bottom but needs horizontal placement flexibility.
- Use `--bottom-margin-scale 0.006` when the user wants the mark close to the bottom edge or says the bottom has blank space.
- Use bottom-right corner when the image has open space there.
- Neutral gray text.
- Semi-transparent white backing for legibility.
- Keep label inside image bounds and away from platform UI, dimensions, badges, price text, or product-critical details.

Opacity guidance:

- If the user asks to fade or淡化 the mark, use about `--background-alpha 120 --text-alpha 160`.
- If the user asks for stronger compliance visibility, use about `--background-alpha 210 --text-alpha 255`.
- Do not make the label so transparent that it is unreadable at mobile thumbnail size.

## Verification

After processing:

1. Print dimensions for all edited images.
2. Create and inspect a contact sheet, preferably with `--preview`.
3. Confirm originals exist with `.original-before-ai-disclosure`.
4. Report which files were updated, label text used, and any source/reference caveat.
