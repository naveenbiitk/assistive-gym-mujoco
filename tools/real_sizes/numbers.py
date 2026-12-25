"""The simple path's numbers for people of real sizes: the best of tools/real_sizes/tune.py, on used people only (card 423)."""

FOLLOWS = {
    'sleeve on': 'speed=0.0457|front=0.0558|past=0.159|higher=0.00307|end=0.985',
    'sleeve off': 'cuff=1|speed=0.111|over=0.0924|high=0.073',
    'bib': '',                                                          # not tuned again: card 390's numbers already do 24 of 24
    'blanket': 'speed=0.129|taut=0.0285|lay=0.268|spread=0.045|above=0.18|before=0.00344',
    'towel': 'speed=0.0997|taut=0.0904|lay=0.291|spread=0.0585|above=0.087|before=0.0318|chin=0.034',
}
#: The simple controller that sees the cloth's edge ('follows, looks, tuned for real sizes'). Card 423's numbers until card 433's search on real sizes has ended.
LOOKS = {task: FOLLOWS[task] for task in ('blanket', 'towel')}
