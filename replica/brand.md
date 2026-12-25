# Codeingo brand check

Run on 2026-12-23 with the `replica-brand` skill. App checked against: **Duolingo**.
These are screening checks, not legal advice. Before spending money on a name,
a trademark lawyer should do a proper search.

## Fixes applied (2026-12-23, branch `brand/duolingo-check`)

- All 6 Duolingo mentions rewritten. `sweep.py` now reports **clean** (exit 0).
- Light theme contrast: **0 AA failures** (was 4). Primary `#1A64DB`, bad
  `#DC2626`, and new `gold-ink` `#A16207` / `flame-ink` `#C2410C` for text.
  Icons and fills keep the bright gold and flame. Dark theme is unchanged.
- Landing headline "The free, fun and effective way to learn to code!" (close to
  Duolingo's slogan, which the sweep can't catch) is now "Learn to code by
  writing real code, a few minutes a day."
- Not done: renaming, and moving the dark theme off green. Both are your call.

## Verdict

**Medium risk, mostly from the README and marketing, not the code.**

- **Low risk:** colours, domains, the logo/favicon and the mascot. None of them are Duolingo's.
- **The risk** is everything together: a name ending in "-ingo", the tagline
  "Duolingo, but for coding", "Duolingo-style" wording, Nunito font,
  springy 3D buttons, hearts, streaks, XP and a league, plus a green theme.
  Each piece on its own is generic. All together, they point at Duolingo.
- **Name strength:** "Codeingo" is weak as a brand. It is one letter off
  *Codingo* and close to *CodeLingo* / *Codolingo*, which are all
  "Duolingo for coding" projects. That makes it hard to own and hard to
  find in search.

## 1. Sweep: Duolingo traces in the codebase

`sweep.py . --config replica/brand.json` found **6 hits, all the name, 0 colours, 0 domains**:

| file | line | what |
| --- | --- | --- |
| README.md | 3 | tagline "**Duolingo, but for coding.**" |
| README.md | 32 | "winding Duolingo-style map" |
| README.md | 49 | "Duolingo-style feel at 60 fps" |
| backend/app/curriculum/dsl.py | 65 | docstring "like Duolingo" |
| frontend/components/Exercise.jsx | 135 | comment "Duolingo-style word bank" |
| frontend/views/Learn.jsx | 474 | comment "like Duolingo's section header" |

None of these are shown to learners in the app. The README tagline is the one
that matters: it is public on GitHub and invites the comparison.

**Fix:** rewrite the six lines in Codeingo's own words (e.g. "Bite-sized coding
lessons you actually run"). Then the sweep should exit 0.

## 2. Look and feel

| piece | Codeingo | Duolingo | risk |
| --- | --- | --- | --- |
| light accent | blue `#1D6FF2` | green `#58CC02`, blue `#1CB0F6` | low (different blue) |
| dark accent | green `#22C55E` | green `#58CC02` | medium: same colour family as their signature green |
| logo / favicon | white `</>` on a blue rounded square | green owl | low |
| mascot | Codi, a pixel-art screen-faced bot with `</>` arms | Duo, a green owl | low |
| font | Nunito (rounded) | rounded sans | low on its own |
| buttons | springy 3D buttons with a bottom lip | the same style | adds to the overall resemblance |
| mechanics | XP, streak, 5 hearts, league, daily goal | the same set | game mechanics can't be owned, but this exact set adds to the resemblance |

**Option:** if you keep the name, move the dark theme's accent off pure green
(e.g. cyan or amber "terminal" colours) so no theme uses their signature colour.

## 3. Contrast (WCAG AA), current themes

`contrast.py` on both themes in `frontend/app/globals.css`:

| theme | pair | ratio | used as text? | suggested fix |
| --- | --- | --- | --- | --- |
| light | gold on white | 1.89:1 | yes, 18 places (`text-gold`) | `#A16207` for text: 4.92:1 |
| light | flame on white | 2.61:1 | yes, 10 places (`text-flame`) | `#C2410C` for text: 5.18:1 |
| light | bad on white | 4.30:1 | yes, 22 places (`text-bad`) | `#DC2626`: 4.83:1 |
| light | primary on surface | 4.25:1 | links/labels on cards | `#1A64DB`: 5.04:1 on surface |
| dark | on-primary on primary-strong | 4.19:1 | not used | none needed |
| dark | bad-strong on black | 3.40:1 | not used | none needed |

Gold and flame are also used for icon and fill colours, where they're fine. The
cleanest fix is separate text colours (`--gold-text`, `--flame-text`) for light
mode only.

## 4. Name: Codeingo

Search on 2026-12-23 ("Codeingo" app coding): **no app called exactly
"Codeingo" found**. Near names in the same category: Codingo, CodeLingo,
Codolingo, Codeo, Compulingo.

| check | result |
| --- | --- |
| web search | run 2026-12-23: no exact match, crowded near names |
| US trademark (tmsearch.uspto.gov, classes 9, 41, 42) | to run |
| EU trademark (TMview) | to run |
| India trademark (ipindia.gov.in) | to run |
| WIPO Global Brand Database | to run |
| domain (codeingo.com / .app / .dev) | to run |
| App Store and Google Play | to run |
| handles (X, Instagram, GitHub) | to run |

## 5. If you rename: candidates

No "-lingo" / "-ingo" endings, no owl, nothing that echoes Duolingo.
All checks below are **to run**. None have been checked.

| name | style | why |
| --- | --- | --- |
| Bytepath | compound | bite-sized lessons on a learning path |
| Looplet | invented | small loops of practice; short and easy to spell |
| Runwise | compound | "real code, really run" is your strongest difference |
| Stepcode | descriptive | one step at a time; plain |
| Pocketbyte | compound | learn to code from your phone |

You could keep **Codi** as the mascot name with any of these.
