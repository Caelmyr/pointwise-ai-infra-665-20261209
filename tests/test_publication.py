import unittest

from celltrack.errors import RequestError
from celltrack.periodic.metric import scan
from celltrack.periodic.model import Tape
from celltrack.publication.compare import compare
from celltrack.publication.model import Edition, Offer, label, offers_from_values
from celltrack.publication.reporting import ledger
from celltrack.publication.selection import issue


class TestPublication(unittest.TestCase):
    def setUp(self):
        self.tape = Tape.from_values([10, 0, 10], 100, [[10, 10], [40, 20], [10, 10]])
        self.stationary = Offer('closed', (0, 0))
        self.negative = Offer('lefted', (-1, 0))
        self.offers = self.stationary, self.negative
        self.edition = issue(self.tape, scan(self.tape), self.offers)

    def test_unambiguous_publish(self):
        self.assertEqual(self.edition.receipt(), {
            'winding': (0, 0), 'points': ((10, 10), (40, 20), (10, 10)), 'claims': ('closed',),
        })

    def test_multiple_reports_can_share_one_winding(self):
        offers = self.offers + (Offer('same path', (0, 0)),)
        revised = issue(self.tape, scan(self.tape), offers)
        self.assertEqual(revised.claims, ('closed', 'same path'))
        self.assertEqual(revised.winding, self.edition.winding)

    def test_ledger_uses_real_winding(self):
        result = ledger(self.edition)
        self.assertEqual(result['issued'], [{'name': 'closed', 'winding': (0, 0)}])
        self.assertEqual(result['unmet'], [{'name': 'lefted', 'winding': (-1, 0), 'difference': [1, 0]}])
        self.assertFalse(self.edition.report('lefted')['issued'])
        self.assertEqual(self.edition.report('closed')['actual_winding'], (0, 0))
        with self.assertRaises(RequestError):
            self.edition.report('new')

    def test_bad_offers_are_explicit(self):
        row = {'name': 'north', 'winding': [0, 0]}
        for offers in ('bad', [{**row, 'extra': 2}], [row, row], [{**row, 'winding': [True, 0]}]):
            with self.subTest(offers=offers), self.assertRaises(RequestError):
                offers_from_values(offers, self.tape)

    def test_offer_names_count_utf8(self):
        name = '北' * 32
        self.assertEqual(label(name, 'name'), name)
        for value in ('北' * 33, '', 'bad\n', None):
            with self.subTest(value=value), self.assertRaises(RequestError):
                label(value, 'name')

    def test_compare_requires_same_source(self):
        other = Tape.from_values([10, 0, 10], 91, [[10, 10], [40, 20], [10, 10]])
        second = Edition(other, self.edition.lifts, self.offers)
        with self.assertRaises(RequestError):
            compare(self.edition, second, 0, 1)

    def test_compare_grid_positions_not_claim_labels(self):
        alternative = Edition(self.tape, ((0, 0), (-1, 0), (-1, 0)), self.offers)
        result = compare(self.edition, alternative, 0, 2)
        self.assertEqual(result['winding_difference'], (-1, 0))
        self.assertEqual(result['first_only'], ['closed'])
        self.assertEqual(result['second_only'], ['lefted'])
        self.assertEqual([row['frame'] for row in result['changed_frames']], [1, 2])
        self.assertEqual([row['step'] for row in result['changed_legs']], [0])
        self.assertEqual(result['second_extent']['minimum_ticks'], [-90, 10])

    def test_no_offers_still_publishes_track(self):
        empty = issue(self.tape, scan(self.tape), ())
        self.assertEqual(empty.winding, (0, 0))
        self.assertEqual(empty.claims, ())
        self.assertEqual(len(empty.points), 3)

    def test_issue_fulfills_as_many_groups_as_possible(self):
        tape = Tape.from_values([10, 0, 10], 10, [[0, 0], [5, 0], [0, 0]])
        offers = (Offer('one-positive', (1, 0)), Offer('neg-a', (-1, 0)), Offer('neg-b', (-1, 0)))
        edition = issue(tape, scan(tape), offers)
        self.assertEqual(edition.winding, (-1, 0))
        self.assertEqual(edition.claims, ('neg-a', 'neg-b'))
        self.assertEqual(edition.points, ((0, 0), (-5, 0), (-10, 0)))

    def test_issue_tie_breaks_to_a_stable_legal_track(self):
        tape = Tape.from_values([10, 0, 10], 10, [[0, 0], [5, 0], [0, 0]])
        offers = (Offer('follow-positive', (1, 0)), Offer('follow-negative', (-1, 0)))
        candidates = scan(tape)
        first = issue(tape, candidates, offers)
        second = issue(tape, candidates, offers)
        self.assertEqual(first.lifts, second.lifts)
        self.assertEqual(first.winding, (-1, 0))
        self.assertEqual(len(first.claims), 1)
        for step, (a, b) in enumerate(zip(first.lifts, first.lifts[1:])):
            self.assertIn((b[0] - a[0], b[1] - a[1]), candidates[step])

    def test_unreachable_windings_leave_offers_unmet(self):
        tape = Tape.from_values([10, 0, 10], 10, [[0, 0], [4, 0], [0, 0]])
        offers = (Offer('negative', (-1, 0)), Offer('stationary-a', (0, 0)), Offer('stationary-b', (0, 0)))
        edition = issue(tape, scan(tape), offers)
        self.assertEqual(edition.winding, (0, 0))
        self.assertEqual(edition.claims, ('stationary-a', 'stationary-b'))

    def test_tilted_track_unwraps_across_replica_cells(self):
        tape = Tape.from_values([16, 1, 1], 11, [[0, 0], [5, 0], [0, 0]])
        edition = issue(tape, scan(tape), (Offer('closed', (0, 0)),))
        self.assertEqual(edition.lifts, ((0, 0), (0, -4), (0, 0)))
        self.assertEqual(edition.points, ((0, 0), (5, -44), (0, 0)))
        self.assertEqual(edition.claims, ('closed',))
