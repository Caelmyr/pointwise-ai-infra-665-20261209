from math import isqrt

from .model import Cell, Point, Tape


def displacement(left: Point, right: Point) -> Point:
    return right[0] - left[0], right[1] - left[1]


def distance_squared(cell: Cell, left: Point, right: Point, shift: Point) -> int:
    x, y = cell.cartesian_numerator(displacement(left, cell.lift(right, shift)))
    return x * x + y * y


def _row_nearest(cell: Cell, du: int, base: int) -> tuple[int, list[int]]:
    """Minimize the squared distance over one lifted row.

    ``base`` is the lifted second chart coordinate ``dv + j * period``. The
    horizontal numerator ``width * (du + i * period) + shear * base`` is linear
    in the image index ``i``, so the row minimum sits at the one or two
    integers bracketing the real root ``-(width * du + shear * base) /
    (width * period)``.
    """
    stride = cell.width * cell.period
    vertical = cell.height * base
    root = -(cell.width * du + cell.shear * base)
    low = root // stride
    best = None
    indices = []
    for index in (low, low + 1):
        horizontal = cell.width * (du + index * cell.period) + cell.shear * base
        value = horizontal * horizontal + vertical * vertical
        if best is None or value < best:
            best = value
            indices = [index]
        elif value == best:
            indices.append(index)
    return best, indices


def images(cell: Cell, left: Point, right: Point) -> tuple[Point, ...]:
    """Every cell image whose lifted endpoint is a true nearest image.

    The squared Cartesian distance is exact integer arithmetic, so ties at
    wide scales (for example an exact half-period hop) report every
    equidistant image while a one-tick difference still selects a single
    image. Only rows whose vertical numerator alone stays under the best
    known distance can hold a nearest image, which bounds the scan.
    """
    du, dv = displacement(left, right)
    period = cell.period
    anchor = -((2 * dv + period) // (2 * period))
    bound, _ = _row_nearest(cell, du, dv + anchor * period)
    reach = isqrt(bound // (cell.height * cell.height))
    first = -((reach + dv) // period)
    last = (reach - dv) // period
    best = None
    shifts: list[Point] = []
    for j in range(first, last + 1):
        value, indices = _row_nearest(cell, du, dv + j * period)
        if best is None or value < best:
            best = value
            shifts = [(index, j) for index in indices]
        elif value == best:
            shifts.extend((index, j) for index in indices)
    shifts.sort()
    return tuple(shifts)


def scan(tape: Tape) -> tuple[tuple[Point, ...], ...]:
    return tuple(images(tape.cell, a, b) for a, b in zip(tape.frames, tape.frames[1:]))


def preview(tape: Tape, candidates: tuple[tuple[Point, ...], ...], index: object) -> dict:
    left, right = tape.segment(index)
    selected = candidates[index]
    return {'shifts': selected, 'distance_sq_numerator': distance_squared(tape.cell, left, right, selected[0]),
            'distance_sq_denominator': tape.cell.period**2}
