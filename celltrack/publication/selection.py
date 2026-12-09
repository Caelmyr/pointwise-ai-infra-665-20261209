from ..periodic import Point, Tape
from .model import Edition, Offer


def issue(tape: Tape, candidates: tuple[tuple[Point, ...], ...], offers: tuple[Offer, ...]) -> Edition:
    x = y = 0
    lifts = [(x, y)]
    for choices in candidates:
        i, j = choices[0]
        x += i
        y += j
        lifts.append((x, y))
    return Edition(tape, tuple(lifts), offers)
