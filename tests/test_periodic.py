import unittest

from celltrack.errors import RequestError
from celltrack.periodic.audit import audit_route, inspect_leg
from celltrack.periodic.coordinates import describe_source, describe_span, window_steps
from celltrack.periodic.metric import distance_squared, preview, scan
from celltrack.periodic.model import Cell, Tape


class TestPeriodic(unittest.TestCase):
    def setUp(self):
        self.tape = Tape.from_values([9, 3, 7], 100, [[0, 0], [4, 2], [0, 0]])
        self.steps = scan(self.tape)

    def test_box_validation(self):
        for basis in ([], [4, 5, 4], [4, -5, 4], [65, 0, 1], [0, 0, 1], [1, 0, 0]):
            with self.subTest(basis=basis), self.assertRaises(RequestError):
                Cell.from_values(basis, 100)
        with self.assertRaises(RequestError):
            Cell.from_values([4, 0, 4], False)

    def test_frame_validation(self):
        for frames in ([[1, 0]], [[1, 0], [0, 0]], [[0, -1], [0, -1]], [[100, 0], [100, 0]]):
            with self.subTest(frames=frames), self.assertRaises(RequestError):
                Tape.from_values([9, 3, 7], 100, frames)

    def test_wide_exact_metric(self):
        cell = Cell.from_values([64, -64, 1], 10**18)
        start, stop = (0, 0), (10**18 - 1, 10**18 - 2)
        expected = 64**2 + (10**18 - 2)**2
        self.assertEqual(distance_squared(cell, start, stop, (0, 0)), expected)
        self.assertEqual(cell.lift(stop, (-1, -1)), (-1, -2))

    def test_source_chart_and_step(self):
        tape = Tape.from_values([9, 3, 7], 100, [[1, 2], [8, 6], [1, 2]])
        original = describe_source(tape)
        self.assertEqual(original['initial_cartesian'], ('3/20', '7/50'))
        self.assertEqual(tape.segment(1), ((8, 6), (1, 2)))
        with self.assertRaises(RequestError):
            tape.segment(2)

    def test_preview_movement_is_in_lab_coordinates(self):
        row = preview(self.tape, self.steps, 0)
        self.assertEqual(row['shifts'], ((0, 0),))
        self.assertEqual(row['distance_sq_numerator'], 1960)
        self.assertEqual(row['distance_sq_denominator'], 10000)

    def test_inspect_non_nearest(self):
        audit = inspect_leg(self.tape, self.steps, 0, [-1, 0])
        self.assertEqual(audit['endpoint'], (-96, 2))
        self.assertEqual(audit['cartesian_numerator'], (-858, 14))
        self.assertEqual(audit['distance_sq_numerator'], 858**2 + 14**2)
        self.assertFalse(audit['nearest'])

    def test_audit_route_preserves_all_trial_coordinates(self):
        proposal = audit_route(self.tape, self.steps, [[-1, 0], [1, 0]])
        self.assertFalse(proposal['valid'])
        self.assertEqual(proposal['winding'], [0, 0])
        self.assertEqual(proposal['points'], [(0, 0), (-96, 2), (0, 0)])
        self.assertEqual([row['step'] for row in proposal['failures']], [0, 1])

    def test_windows_preserve_endpoints(self):
        points = ((3, 4), (9, 8), (14, 1))
        self.assertEqual(window_steps(points, 1, 2), (((9, 8), (14, 1), (5, -7)),))
        self.assertEqual(describe_span(self.tape, points, 0, 2), {
            'net_ticks': (11, -3), 'net_cartesian_numerators': (90, -21), 'cartesian_denominator': 100,
        })
        self.assertEqual(window_steps(points, 1, 1), ())
        with self.assertRaises(RequestError):
            self.tape.interval(2, 1)

    def test_native_shift_squares_over_large_scale(self):
        original = Tape.from_values([7, 2, 9], 100, [[1, 3], [8, 13], [1, 3]])
        multiplier = 10**16
        large = Tape.from_values([7, 2, 9], 100 * multiplier,
                                 [[x * multiplier, y * multiplier] for x, y in original.frames])
        ordinary = inspect_leg(original, scan(original), 0, [0, 0])
        magnified = inspect_leg(large, scan(large), 0, [0, 0])
        self.assertEqual(magnified['distance_sq_numerator'], multiplier**2 * ordinary['distance_sq_numerator'])
        self.assertEqual(magnified['distance_sq_denominator'], multiplier**2 * ordinary['distance_sq_denominator'])
        self.assertEqual(magnified['nearest'], ordinary['nearest'])

    def test_skewed_cell_origin_preserves_actual_leg_displacement(self):
        shift_x = 94
        translated = [[(x + shift_x) % 100, y] for x, y in self.tape.frames]
        tape = Tape.from_values([9, 3, 7], 100, translated)
        holds = scan(tape)
        for step in (0, 1):
            first = inspect_leg(self.tape, self.steps, step, list(self.steps[step][0]))
            rotated = inspect_leg(tape, holds, step, list(holds[step][0]))
            self.assertEqual(first['native_displacement'], rotated['native_displacement'])
            self.assertEqual(first['distance_sq_numerator'], rotated['distance_sq_numerator'])

    def test_tilted_cell_nearest_image_spans_replica_cells(self):
        tape = Tape.from_values([16, 1, 1], 11, [[0, 0], [5, 0], [0, 0]])
        steps = scan(tape)
        self.assertEqual(steps, (((0, -4),), ((0, 4),)))
        for step, shift in enumerate(((0, -4), (0, 4))):
            row = preview(tape, steps, step)
            self.assertEqual(row['shifts'], (shift,))
            self.assertEqual(row['distance_sq_numerator'], 3232)
            self.assertLess(row['distance_sq_numerator'], 6400)

    def test_half_period_tie_lists_every_equidistant_image(self):
        period = 10**18
        exact = Tape.from_values([10, 0, 10], period, [[0, 0], [period // 2, 0], [0, 0]])
        self.assertEqual(scan(exact)[0], ((-1, 0), (0, 0)))
        under = Tape.from_values([10, 0, 10], period, [[0, 0], [period // 2 - 1, 0], [0, 0]])
        self.assertEqual(scan(under)[0], ((0, 0),))
        over = Tape.from_values([10, 0, 10], period, [[0, 0], [period // 2 + 1, 0], [0, 0]])
        self.assertEqual(scan(over)[0], ((-1, 0),))

    def test_sheared_corner_hop_splits_tie_by_actual_distance(self):
        period = 10**18
        tape = Tape.from_values([10, 3, 10], period,
                                [[0, 0], [period // 2, period // 2], [0, 0]])
        self.assertEqual(scan(tape)[0], ((-1, 0), (0, -1)))
        orthogonal = Tape.from_values([10, 0, 10], period,
                                      [[0, 0], [period // 2, period // 2], [0, 0]])
        self.assertEqual(scan(orthogonal)[0], ((-1, -1), (-1, 0), (0, -1), (0, 0)))
