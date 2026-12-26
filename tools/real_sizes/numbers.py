"""The simple path's numbers for people of real sizes: the best of tools/real_sizes/tune.py, on used people only (card 423)."""

FOLLOWS = {
    'sleeve on': 'speed=0.2137|front=0.05867|past=0.2058|higher=-0.02608|end=1.054',      # card 458, searched on the repaired body until more search brought nothing; before it speed=0.1889|front=0.05033|past=0.2603|higher=-0.0248|end=0.9659 (card 433, old body)
    'sleeve off': 'cuff=1|speed=0.02116|over=0.07058|high=0.2503',      # card 458, repaired body, --start way; before it speed=0.111|over=0.0924|high=0.073 (card 423, old body and start)
    'bib': '',                                                          # not tuned again: card 390's numbers already do 24 of 24
    'blanket': 'speed=0.129|taut=0.0285|lay=0.268|spread=0.045|above=0.18|before=0.00344',
    'towel': 'speed=0.0997|taut=0.0904|lay=0.291|spread=0.0585|above=0.087|before=0.0318|chin=0.034',
}
#: The simple controller that sees the cloth's edge ('follows, looks, tuned for real sizes'), searched until more search brought nothing (card 433). Towel: the usual body's numbers stayed the best, the chest has its own. All found on the body before card 453's repair. On the repaired one card 458 searched the blanket again and found nothing better, so its numbers stay.
LOOKS = {
    'blanket': 'speed=0.211|taut=-0.003763|lay=0.228|spread=-0.09518|above=0.3472|before=0.05739',
    'towel': 'speed=0.05867|taut=0.005531|lay=0.2337|spread=-0.03927|above=0.1663|before=-0.009385|chin=0.05305',
    ('towel', 'chest'): 'speed=0.06752|taut=0.053|lay=0.2569|spread=0.06863|above=0.06976|before=0.07056|chin=0.03769',
}
