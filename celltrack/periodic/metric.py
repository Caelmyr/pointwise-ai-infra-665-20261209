from .model import Cell, Point, Tape


def displacement(left: Point, right: Point) -> Point:
    return right[0] - left[0], right[1] - left[1]


def nearest_axis(delta: int, stride: int) -> int:
    return -((2 * delta + stride) // (2 * stride))


def images(cell: Cell, left: Point, right: Point) -> tuple[Point, ...]:
    dx, dy = displacement(left, right)
    return ((nearest_axis(dx, cell.period), nearest_axis(dy, cell.period)),)


def distance_squared(cell: Cell, left: Point, right: Point, shift: Point) -> int:
    x, y = cell.cartesian_numerator(displacement(left, cell.lift(right, shift)))
    return x * x + y * y


def scan(tape: Tape) -> tuple[tuple[Point, ...], ...]:
    return tuple(images(tape.cell, a, b) for a, b in zip(tape.frames, tape.frames[1:]))


def preview(tape: Tape, candidates: tuple[tuple[Point, ...], ...], index: object) -> dict:
    left, right = tape.segment(index)
    selected = candidates[index]
    return {'shifts': selected, 'distance_sq_numerator': distance_squared(tape.cell, left, right, selected[0]),
            'distance_sq_denominator': tape.cell.period**2}
