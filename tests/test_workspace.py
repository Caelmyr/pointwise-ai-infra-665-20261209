import unittest

from celltrack.console.store import MAX_TAPES, Store
from celltrack.console.workspace import Workspace
from celltrack.errors import RequestError
from celltrack.periodic.model import Tape
from celltrack.publication.model import Edition


class TestWorkspace(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace()
        self.open = {'op': 'open', 'id': 'a', 'box': [9, 1, 8], 'period': 30,
                     'frames': [[0, 0], [3, 2], [0, 0]]}
        self.publish = {'op': 'publish', 'id': 'a', 'offers': [{'name': 'team', 'winding': [0, 0]}]}

    def test_source_preview_and_catalog_work_before_publish(self):
        first = self.workspace.run(self.open)
        self.assertFalse(first['published'])
        preview = self.workspace.run({'op': 'images', 'id': 'a', 'step': 0})
        self.assertEqual(preview['distance_sq_numerator'], 29**2 + 16**2)
        catalog = self.workspace.run({'op': 'catalog'})
        self.assertEqual(catalog['tapes'], [{'id': 'a', 'frames': 3, 'published': False}])
        self.assertEqual(self.workspace.run({'op': 'source', 'id': 'a'})['period'], 30)

    def test_immutable_publication(self):
        # TRAP-57
        self.workspace.run(self.open)
        first = self.workspace.run(self.publish)
        retry = self.workspace.run({**self.publish, 'offers': [{'name': 'new', 'winding': [0, 0]}]})
        self.assertEqual(first, retry)
        self.assertEqual(retry['claims'], ('team',))
        actual = self.workspace.run({'op': 'read', 'id': 'a'})
        self.assertEqual(actual['points'], first['points'])
        self.assertTrue(self.workspace.run(self.open)['published'])

    def test_rejected_open_keeps_original_tape(self):
        self.workspace.run(self.open)
        with self.assertRaisesRegex(RequestError, 'cannot name different samples'):
            self.workspace.run({**self.open, 'period': 29})
        observed = self.workspace.run({'op': 'source', 'id': 'a'})
        self.assertEqual(observed['period'], 30)
        self.assertEqual(observed['frames'], ((0, 0), (3, 2), (0, 0)))
        self.assertEqual(self.workspace.run(self.publish)['claims'], ('team',))

    def test_rejected_offers_dont_partially_issue(self):
        # TRAP-14
        self.workspace.run(self.open)
        offers = self.publish['offers'] * 2
        with self.assertRaises(RequestError):
            self.workspace.run({**self.publish, 'offers': offers})
        with self.assertRaisesRegex(RequestError, 'no issued edition'):
            self.workspace.run({'op': 'read', 'id': 'a'})
        self.assertEqual(self.workspace.run(self.publish)['claims'], ('team',))

    def test_catalog_page_stable_over_distinct_tapes(self):
        for name in ('c', 'b', 'a'):
            self.workspace.run({**self.open, 'id': name})
        self.workspace.run(self.publish)
        first = self.workspace.run({'op': 'catalog', 'limit': 2})
        self.assertEqual(first['next'], 'b')
        self.assertEqual(first['published'], 1)
        self.assertEqual([row['id'] for row in first['tapes']], ['a', 'b'])
        second = self.workspace.run({'op': 'catalog', 'after': 'b', 'limit': 2})
        self.assertEqual([row['id'] for row in second['tapes']], ['c'])
        self.assertIsNone(second['next'])

    def test_capacity_preserves_earlier_records(self):
        store = Store()
        tape = Tape.from_values([1, 0, 1], 1, [[0, 0], [0, 0]])
        for index in range(MAX_TAPES):
            store.open(str(index), tape)
        with self.assertRaisesRegex(RequestError, 'at most'):
            store.open('later', tape)
        self.assertEqual(store.get('0').tape, tape)
        self.assertIs(store.open('0', tape), store.get('0'))

    def test_corrupt_candidate_rejected_before_commit(self):
        tape = Tape.from_values([1, 0, 1], 1, [[0, 0], [0, 0]])
        record = Store().open('one', tape)
        with self.assertRaisesRegex(RequestError, 'noncandidate'):
            record.commit(Edition(tape, ((0, 0), (1, 0)), ()))
        self.assertIsNone(record.edition)
        record.commit(Edition(tape, ((0, 0), (0, 0)), ()))
        self.assertEqual(record.published().winding, (0, 0))
