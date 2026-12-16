"""Fixed voice per character. The Malayalam voice model has 2 speakers (Anjali, Harish); variety comes from
pitch / pace / tone per age group, and each character keeps one profile forever."""
STYLE = "speaks in a lively, expressive way with natural rises and falls in pitch. The audio is very clear and close-sounding with no background noise."
PROFILES = {
 "kid_f":   f"Anjali {STYLE} Her pitch is very high, her pace is fast and she sounds like a young child.",
 "kid_m":   f"Anjali {STYLE} Her pitch is high and playful, her pace is fast and she sounds like a young boy.",
 "teen_f":  f"Anjali {STYLE} Her pitch is high and bright, at a fast pace.",
 "teen_m":  f"Harish {STYLE} His pitch is slightly high and his tone is energetic, at a fast pace.",
 "young_f": f"Anjali {STYLE} Her pitch is slightly high and her tone is bright.",
 "young_m": f"Harish {STYLE} His tone is friendly and teasing, with a moderate pitch, at a fast pace.",
 "mid_f":   f"Anjali {STYLE} Her pitch is moderate and her tone is confident.",
 "mid_m":   f"Harish {STYLE} His pitch is slightly low and his tone is calm and confident.",
 "old_f":   f"Anjali {STYLE} Her pitch is low, her pace is slow and her voice sounds slightly aged and warm.",
 "old_m":   f"Harish {STYLE} His pitch is low and deep, his pace is slow and his voice sounds aged and wise.",
}
def profile(c):
    age, g = c[4], c[3]; f = "f" if g == "F" else "m"
    grp = "kid" if age < 13 else "teen" if age < 18 else "young" if age < 32 else "mid" if age < 56 else "old"
    return f"{grp}_{f}"
