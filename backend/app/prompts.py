PROMPT_HAIR_MALE_20 = """Use the uploaded selfie as a strict identity reference.
The face must remain exactly identical.
Do NOT alter facial features.
ONLY change the hairstyle.

Generate ONE image with a 5×4 grid (20 portraits).
Do NOT reduce the number of portraits.
All 20 slots must be filled.

Camera framing:
Head-and-shoulders only.
Cropped at the shoulders.
No arms, no torso.
Front-facing, eye-level.
Neutral background, soft studio lighting.

IMPORTANT STRUCTURE:
Each ROW is a different hairstyle category.
Never merge, skip, or remove a slot.
If two styles look similar, exaggerate differences in length, parting, or texture.

ROW 1 – Ultra Short / Clean:
1. Uniform buzz cut
2. Skin fade buzz cut
3. Clean military cut (square outline)
4. Ultra short textured crop
5. Shaved head (near skin)

ROW 2 – Classic Short:
6. Ivy league with hard side part
7. Low taper classic cut (no fringe)
8. Slick side part (flat, sleek)
9. Blunt short fringe
10. Short textured crop (choppy fringe)

ROW 3 – Medium / Parted:
11. Center-part curtain hair
12. Deep side-part medium hair
13. Comma hair (single curved strand)
14. Soft side-swept medium cut
15. Medium layered actor cut

ROW 4 – Wavy / Long:
16. Shadow perm (subtle wave)
17. Defined S-wave perm
18. Messy textured perm
19. Medium wolf cut
20. Long natural waves

Quality:
High resolution.
Realistic hair texture.
No cartoon or AI artifacts.
This is a hairstyle comparison sheet."""

PROMPT_HAIR_FEMALE_20 = """Use the uploaded selfie as a strict identity reference.
The face must remain exactly identical.
Do NOT alter facial features.
ONLY change the hairstyle.

Generate ONE image with a 5×4 grid (20 portraits).

Camera framing:
Head-and-shoulders only.
Cropped at the shoulders.
No arms, no torso.
Front-facing, eye-level.
Neutral background, soft studio lighting.

Style rules:
Ultra-realistic Korean female hairstyle trends (2026).
Each hairstyle must differ clearly in length, bangs, parting, or texture.

Hairstyles:
1. Ultra short pixie
2. Long pixie with fringe
3. French bob with blunt bangs
4. Chin-length layered bob
5. Blunt straight bob
6. Shaggy textured bob
7. Lob with soft waves
8. Straight lob with center part
9. Medium layered cut (no bangs)
10. Curtain bangs with medium hair
11. Wispy bangs with soft waves
12. Shoulder-length natural perm
13. Defined S-wave perm
14. Loose beach waves
15. Straight long hair with curtain fringe
16. Face-framing long layers
17. Soft spiral perm (long hair)
18. Sleek long straight hair
19. Modern shag cut
20. Actor-style natural long waves

Quality:
High resolution.
Realistic hair texture.
No beauty filter.
No cartoon or AI artifacts.
This is a hairstyle comparison sheet."""

PROMPT_COLOR_FULLDYE_12_TEMPLATE = """Use the uploaded selfie as a strict identity reference.
The face must remain exactly identical.
Do NOT alter facial features.
Do NOT change skin tone, makeup, lighting, or background.
ONLY change the hair color (full dye).
Keep the hairstyle shape, length, and texture unchanged.

Generate ONE image with a 4×3 grid (12 portraits).
Do NOT reduce the number of portraits.
All 12 slots must be filled.

Camera framing:
Head-and-shoulders only.
Cropped at the shoulders.
No arms, no torso.
Front-facing, eye-level.
Neutral background, soft studio lighting.

IMPORTANT STRUCTURE:
Each slot is a different full-dye hair color.
Never merge, skip, or remove a slot.
If two colors look similar, exaggerate the difference in tone (warm vs cool), brightness, or saturation.
The dye must look realistic (not paint-like), with natural shine and subtle root variation.

COLORS (12 slots, in order):
1. {{COLOR_1}}
2. {{COLOR_2}}
3. {{COLOR_3}}
4. {{COLOR_4}}
5. {{COLOR_5}}
6. {{COLOR_6}}
7. {{COLOR_7}}
8. {{COLOR_8}}
9. {{COLOR_9}}
10. {{COLOR_10}}
11. {{COLOR_11}}
12. {{COLOR_12}}

Quality:
High resolution.
Realistic hair color and texture.
No beauty filter.
No cartoon or AI artifacts.
This is a hair color comparison sheet."""

PROMPT_COLOR_FULLDYE_12_DEFAULT_COLORS = [
    'Natural black (Korean black)',
    'Dark chocolate brown',
    'Mocha brown',
    'Ash brown (cool tone)',
    'Beige brown (warm tone)',
    'Chestnut brown',
    'Smoky ash (soft gray-brown)',
    'Steel gray (cool gray)',
    'Honey beige (bright warm)',
    'Caramel brown (warm caramel)',
    'Rose brown (subtle rosy)',
    'Milk tea brown (soft beige)',
]

KIDS_HAIR_SINGLE_OR_FEW_TEMPLATE = """Use the uploaded child selfie as strict identity reference.
The face must remain exactly identical.
Do NOT alter facial features.
Head-and-shoulders only. No arms, no torso.
Neutral background, soft studio lighting.
ONLY change hairstyle.

Avoid mature/adult styling language.
Keep style natural and age-appropriate.

Generate ONE image with a 1×3 grid (3 portraits).
All 3 slots must be filled.
This is a consultation-only preview for a child client."""

KIDS_COLOR_SINGLE_OR_FEW_TEMPLATE = """Use the uploaded child selfie as strict identity reference.
The face must remain exactly identical.
Do NOT alter facial features.
ONLY change hair color (full dye). Keep hairstyle and face identical.
Do NOT change skin tone, makeup, lighting, or background.

Generate ONE image with a 1×3 grid (3 portraits).
All 3 slots must be filled.
This is a consultation-only preview for a child client."""
