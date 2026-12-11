---
name: original-work
description: Use when the user says be creative, free style, make it nice or original; for any creative work such as design, text, slides, posters, UI, names and slogans; and whenever generic, template-looking, AI-made "slop" output must be avoided.
---

# Original work: free style is not slop

## Definition
The freedom is in **choosing a direction**, not in the quality gate. "Free style" means: reject the ordinary default and take a reasoned risk. It does not mean random.

## Flow (required, in order)
1. Open the **brainstorming** skill. If the user wants a direct result, skip the "ask first" steps of brainstorming, frontend-slides and similar skills: write your assumptions in one line and go on; ask one question only if a single missing fact would change the result.
2. **Make it concrete:** for whom, where it will be used, the user's real content and data. No placeholders, no lorem ipsum, no invented statistics.
3. **Three directions:** write 3 clearly different directions. Give each a real-world inspiration (a period, a craft, a place, an object; "modern and minimal" is not an inspiration) and a risk. The three come from different fields (no theme twice). Pick one and say why.
4. **Signature decision:** add one unexpected thing that serves the work.
5. **Constraint:** set one limit, such as the number of colours, one font family or one material.
6. Make a **draft**.
7. **Slop check:** have a fresh agent, DIFFERENT from the builder, check the draft against the list below. Ask for evidence and a fix for each sign.
8. **Revise;** go back to 7 if needed.

## Unslop for UI work
If you build a screen, site, app or dashboard, even when it came up at the end of another task, open the `unslop` skill (third-party) before delivery and follow it:
- Run the slop check of step 7 with unslop's `references/signs.md` list; apply fixes in its pass order (spacing, colour, icons, copy, type, layout, details, visuals, motion), with values from `references/tokens.md`.
- If the user does not want to be asked about options: write the five-line direction, mention it in the answer and apply it without waiting. Ask only if the product's brand, name or content would change.
- Web visual craft -> `unslop`. Mobile screens (Android/Compose, iOS, Flutter), UX review and scored report -> `unslop-anything`. Both: first unslop-anything review + detector, then unslop passes, then the detector again.
- Without sub-agents (some Codex/Gemini setups) do the check yourself and say in the answer: "unslop check: <number of signs found>, fixed".

## Slop signs

**Visual**
- Purple-blue gradient
- Default Inter / Roboto / Poppins
- Everything centred
- Three equal cards plus a hero with icons
- Glass effect everywhere (glassmorphism)
- Emoji bullets
- Stock illustration
- Meaningless 3D blobs
- The same shadow and rounded corners on every card

**Text (any language)**
- "In today's world", "an essential part of our lives", "plays an important role", "in conclusion"
- "Discover", "experience", "take it to the next level"
- "Not only ... but also ..."
- Unleash / Elevate / Seamless / Revolutionize
- Lists of three adjectives
- Every paragraph opening with a bold heading
- Needless long dashes
- Over-the-top praise
- Marketing copy that ends with a question

**Code / UI**
- An obvious default template component set
- Animation with no purpose

## The user's voice
For text written in the user's voice (reports, homework, messages), read the user's writing style note in the vault if one exists (for example `knowledge/writing-style.md`) and follow it.

## Related skills
- UI: frontend-design
- Slides: frontend-slides
- Posters: canvas-design (Claude plugin)

## Write at delivery
- The chosen direction and why
- The signature decision
- The slop check result: which signs were found and how they were fixed
