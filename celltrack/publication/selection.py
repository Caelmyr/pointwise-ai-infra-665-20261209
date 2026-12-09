from ..periodic import Point, Tape
from .model import Edition, Offer


def issue(tape: Tape, candidates: tuple[tuple[Point, ...], ...], offers: tuple[Offer, ...]) -> Edition:
    """Commit one actual unwrapped track through the nearest images.

    Every leg takes one of its true nearest images. Among the windings those
    choices can reach, the committed track fulfills as many offer groups as
    possible; ties resolve to the lexicographically smallest winding and then
    to the lexicographically smallest shift sequence, so the edition is
    stable across retries.
    """
    legs = len(candidates)
    suffix: list[set[Point]] = [set() for _ in range(legs + 1)]
    suffix[legs] = {(0, 0)}
    for step in range(legs - 1, -1, -1):
        suffix[step] = {(x + i, y + j) for i, j in candidates[step] for x, y in suffix[step + 1]}
    groups: dict[Point, int] = {}
    for offer in offers:
        groups[offer.winding] = groups.get(offer.winding, 0) + 1
    target = min(suffix[0], key=lambda winding: (-groups.get(winding, 0), winding))
    lifts = [(0, 0)]
    x = y = 0
    for step, shifts in enumerate(candidates):
        for i, j in sorted(shifts):
            if (target[0] - x - i, target[1] - y - j) in suffix[step + 1]:
                x += i
                y += j
                lifts.append((x, y))
                break
    return Edition(tape, tuple(lifts), offers)
