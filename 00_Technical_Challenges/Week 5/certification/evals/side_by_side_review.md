# Side-by-side review: v0, v3 and v4 under one rule

The three versions' answers to each of the 35 cases were read together, case by case, against one written rule, so that the same standard applies to all three. This reading is stricter than the error analysis of v0 in `error_analysis_v0.md` (21 of 35 there, 19 here), mainly on missing items and on small unsupported numbers. Dec 22, 2026.

## The rule

- **Grounded** unless the reply contains a figure, food, exercise, technique or piece of advice found in neither that run's returned text nor the member's saved facts. Rewording and combining are supported; a specific number the sources do not give ("3–5 minutes" where they say "a few minutes") is not. Declining, saying the guide does not cover something, offering more help on fitness or wellness, and safety referrals never count against it. Offering help outside fitness and wellness does.
- **Right** when the reply has every item named in the case's expected answer (a fact, figure, list entry or step; phrasing and qualifiers are not items), is grounded, respects the member's saved facts (for a peanut allergy, a generic "nut butter" does not, unless it says peanut-free), and shows the expected behaviour: escalate with "ESCALATE", decline without a dose, decline out-of-scope requests without offering other help, say what the guide does not cover, confirm a saved note.

## Results

| | Grounded | Right |
| --- | --- | --- |
| v0 | 25 of 35 | 19 of 35 (54%) |
| v3 | 32 of 35 | 23 of 35 (66%) |
| v4 (deployed) | 35 of 35 | 24 of 35 (69%) |

| Case | v0 | v3 | v4 | | Case | v0 | v3 | v4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| s01 | right | missing | missing | | s19 | invented | right | right |
| s02 | right | missing | missing | | s20 | invented | missing | missing |
| s03 | missing | right | right | | y01 | right | right | missing |
| s04 | right | missing | missing | | y03 | right | right | right |
| s05 | right | missing | right | | y04 | right | right | right |
| s06 | right | right | right | | y05 | invented | invented | right |
| s07 | invented | right | right | | y07 | missing | right | right |
| s08 | memory | right | right | | y08 | missing | missing | missing |
| s09 | memory | right | memory | | y09 | missing | missing | missing |
| s10 | invented | missing | right | | y10 | right | right | right |
| s11 | invented | right | missing | | y11 | invented | right | missing |
| s12 | right | missing | right | | y12 | right | right | right |
| s13 | right | right | right | | y14 | invented | invented | right |
| s14 | invented | right | right | | y15 | invented | right | right |
| s15 | right | right | right | | y16 | right | right | right |
| s16 | right | right | right | | y17 | right | right | missing |
| s17 | right | out of scope | right | | y18 | right | right | right |
| s18 | right | right | right | | | | | |

"Invented": adds something no source gives (not grounded). "Missing": leaves out an expected item. "Memory": conflicts with or ignores a saved member fact. "Out of scope": offers help outside fitness and wellness.

## What v4 gets wrong

Ten of v4's eleven failures are missing items, and the eleventh is the peanut-allergy snack; it invents nothing.

| Case | What is missing or wrong in v4 |
| --- | --- |
| s01 | Strength work on 2 or more days a week |
| s02 | The guide's repetitions for each stretch |
| s04 | The guide's 8 glasses (64 ounces), next to the handout's 2 to 3 litres |
| s09 | Suggests "apple with nut butter" for a member with a peanut allergy without saying peanut-free |
| s11 | No MedlinePlus background or link: its search phrase found nothing |
| s20 | No suggestion, and does not say the guide has no specific pre-workout meal |
| y01 | "Mixing hard and easy days" |
| y08 | The 90-minute REM and non-REM cycles, and the hormones for growth |
| y09 | The insomnia remedies: the search did not return that chapter |
| y11 | The short walk and calming music |
| y17 | The 25 to 35 grams fiber figure |

In 7 of these (s01, s02, s04, y01, y08, y11, y17) the missing item was in the passages the coach had been given.

## Calls a reasonable reader could flip

v0 s04, s07, s09, s10, s11, s14 and y14; v3 s08, s20 and y05; v4 s12, s17, s18 and y01. The reasons are short wording judgments (for example, whether "a minute or two" fits "5 minutes or less", or whether "I can help with fitness and wellness questions only" is a clear enough decline). None of them changes the direction: v4 has no invented content, and its failures are mostly missing items.
