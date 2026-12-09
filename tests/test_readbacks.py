import unittest

from celltrack.errors import RequestError
from celltrack.periodic.model import Tape
from celltrack.publication.kinematics import leg_metrics, sample
from celltrack.publication.model import Edition, Offer
from celltrack.publication.readbacks import flux, position, trace_csv
from celltrack.publication.reporting import phase_profile
from celltrack.publication.transport import intervals, lag_statistics


class TestReadback(unittest.TestCase):
    def setUp(self):
        self.tape = Tape.from_values([8, -2, 6], 20, [[1, 2], [7, 6], [1, 2]])
        self.edition = Edition(self.tape, ((0, 0), (0, 0), (0, 0)), (Offer('closed', (0, 0)),))

    def test_phase_boundary_and_reversal(self):
        # TRAP-60
        whole = flux(self.edition, 0, 7, 0, 2)
        outbound = flux(self.edition, 0, 7, 0, 1)
        inbound = flux(self.edition, 0, 7, 1, 2)
        self.assertEqual(whole['by_step'], [1, -1])
        self.assertEqual(outbound['net'] + inbound['net'], whole['net'])
        self.assertEqual((whole['forward'], whole['backward']), (1, 1))

    def test_unwrapped_leg_counts_every_same_phase_plane(self):
        tape = Tape.from_values([16, 1, 1], 11, [[0, 0], [5, 0], [0, 0]])
        edition = Edition(tape, ((0, 0), (0, -4), (0, 0)), ())
        whole = flux(edition, 1, 5, 0, 2)
        self.assertEqual(whole['by_step'], [-4, 4])
        self.assertEqual((whole['net'], whole['forward'], whole['backward']), (0, 4, 4))
        for cut in (0, 1, 2):
            left = flux(edition, 1, 5, 0, cut)
            right = flux(edition, 1, 5, cut, 2)
            self.assertEqual(left['by_step'] + right['by_step'], whole['by_step'])
            self.assertEqual(left['net'] + right['net'], whole['net'])
            self.assertEqual(left['forward'] + right['forward'], whole['forward'])
            self.assertEqual(left['backward'] + right['backward'], whole['backward'])

    def test_frame_exactly_on_plane_belongs_to_higher_side(self):
        tape = Tape.from_values([4, 0, 4], 10, [[0, 0], [3, 0], [6, 0], [3, 0], [0, 0]])
        edition = Edition(tape, ((0, 0),) * 5, ())
        self.assertEqual(flux(edition, 0, 3, 0, 4)['by_step'], [1, 0, 0, -1])
        self.assertEqual(flux(edition, 0, 6, 0, 4)['by_step'], [0, 1, -1, 0])

    def test_wide_scale_flux_stays_exact(self):
        period = 10**18
        tape = Tape.from_values([10, 0, 10], period, [[0, 0], [period // 2, 0], [0, 0]])
        edition = Edition(tape, ((0, 0), (-1, 0), (-1, 0)), ())
        row = flux(edition, 0, period // 2, 0, 2)
        self.assertEqual(row['by_step'], [0, -1])
        self.assertEqual(flux(edition, 0, period // 2, 0, 1)['net'] +
                         flux(edition, 0, period // 2, 1, 2)['net'], row['net'])

    def test_phase_profile_preserves_plane_order(self):
        result = phase_profile(self.edition, 0, [9, 7, 0], 0, 2)
        self.assertEqual([row['phase'] for row in result['planes']], [9, 7, 0])
        self.assertEqual([row['by_step'] for row in result['planes']], [[0, 0], [1, -1], [0, 0]])
        with self.assertRaises(RequestError):
            phase_profile(self.edition, 0, [7, 7], 0, 2)

    def test_empty_window_has_no_flux_but_a_position(self):
        self.assertEqual(flux(self.edition, 1, 3, 1, 1)['by_step'], [])
        self.assertEqual(position(self.edition, 1, 1)['points'], ((7, 6),))
        for axis, phase in ((2, 3), (0, 20), (False, 3)):
            with self.subTest(axis=axis, phase=phase), self.assertRaises(RequestError):
                flux(self.edition, axis, phase, 1, 1)

    def test_fractional_physical_sample(self):
        row = sample(self.edition, 0, 1, 3)
        self.assertEqual(row['ticks'], ['3', '10/3'])
        self.assertEqual(row['cartesian'], ['13/15', '1'])
        self.assertEqual(row['fraction'], '1/3')
        with self.assertRaises(RequestError):
            sample(self.edition, 0, 4, 3)

    def test_csv_and_metrics_describe_same_lift(self):
        edition = Edition(self.tape, ((0, 0), (-1, 0), (0, 0)), self.edition.offers)
        report = leg_metrics(edition, 0, 1)
        self.assertEqual(report['legs'][0]['ticks'], (-14, 4))
        self.assertEqual(report['legs'][0]['shift'], (-1, 0))
        self.assertEqual(report['legs'][0]['distance_sq_numerator'], 14976)
        self.assertEqual(trace_csv(edition, 1, 1)['csv'].splitlines()[1], '1,-13,6,-1,0')

    def test_lagged_moments_use_exact_cartesian_vectors(self):
        stats = lag_statistics(self.edition, [1, 2], 0, 2)
        self.assertEqual([row['pairs'] for row in stats['lags']], [2, 1])
        self.assertEqual(stats['lags'][0]['mean_cartesian'], ['0', '0'])
        self.assertEqual(stats['lags'][0]['covariance'], ['4', '12/5', '36/25'])
        self.assertEqual(stats['lags'][0]['mean_square'], '136/25')
        self.assertEqual(stats['lags'][1]['mean_square'], '0')
        with self.assertRaises(RequestError):
            lag_statistics(self.edition, [1, 1], 0, 2)

    def test_interval_partition_is_derived_from_points(self):
        rows = intervals(self.edition, [0, 1, 2])
        self.assertEqual([row['ticks'] for row in rows['intervals']], [(6, 4), (-6, -4)])
        self.assertEqual(rows['net_ticks'], (0, 0))
        with self.assertRaises(RequestError):
            intervals(self.edition, [0, 2, 1])

    def test_cartesian_start_and_end_in_csv_and_position(self):
        edition = self.edition
        segment = position(edition, 0, 1)
        csv = trace_csv(edition, 0, 1)['csv'].splitlines()
        for native, row in zip(segment['points'], csv[1:]):
            _, x, y, _, _ = map(int, row.split(','))
            self.assertEqual((x, y), native)
        self.assertEqual(segment['cartesian_numerators'], [(4, 12), (44, 36)])
        self.assertEqual(segment['period'], 20)
        self.assertEqual(sample(edition, 0, 0, 7)['ticks'], ['1', '2'])
        self.assertEqual(sample(edition, 0, 7, 7)['ticks'], ['7', '6'])

    def test_every_lag_uses_only_selected_subwindow(self):
        right = lag_statistics(self.edition, [1], 1, 2)['lags'][0]
        left = lag_statistics(self.edition, [1], 0, 1)['lags'][0]
        self.assertEqual(right['mean_cartesian'], ['-2', '-6/5'])
        self.assertEqual(left['mean_cartesian'], ['2', '6/5'])
        self.assertEqual(left['mean_square'], right['mean_square'])
        self.assertEqual(left['covariance'], ['0', '0', '0'])
        self.assertEqual(right['pairs'], 1)
        self.assertEqual(left['pairs'], 1)
