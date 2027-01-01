"""People whom nobody may simulate: the numbers kept for a final test. Every scene that draws a person from a number asks here first, so no runner, search or training can use one, whatever it checks by itself.

Only the paper's runner opens them, one person for one run, after it has looked at the approval of that stage (tools/paper1/run.py). A refusal draws nobody and simulates nothing.
"""
PEOPLE = ((500000, 500299), (620000, 620299), (876000, 876299))          # both ends count. The first two blocks are used up, the third is kept for the next final runs
OPEN = set()                                                            # whom the paper's runner has opened in this process


class Closed(RuntimeError):
    pass


def closed(person):
    return any(lo <= person <= hi for lo, hi in PEOPLE)


def ask(person):
    """Refuses a closed person. ``person``: the number that a scene is drawn from; None is nobody in particular."""
    if person is not None and closed(int(person)) and int(person) not in OPEN:
        raise Closed('person %d is kept for a final test and closed' % person)


def nobody(people):
    """Refuses a list that has a closed person in it, before anything starts."""
    for p in people:
        ask(p)
