from io import BytesIO, StringIO
import json
import unittest

from celltrack.console.wire import serve


def process(requests):
    payload = b''.join(json.dumps(row).encode() + b'\n' for row in requests)
    replies = StringIO()
    serve(BytesIO(payload), replies)
    return [json.loads(line) for line in replies.getvalue().splitlines()]


class TestSession(unittest.TestCase):
    def setUp(self):
        self.first = {'id': 'a', 'op': 'open', 'box': [8, 1, 8], 'period': 32,
                      'frames': [[1, 2], [5, 8], [1, 2]]}
        self.publish = {'id': 'a', 'op': 'publish', 'offers': [{'name': 'loop', 'winding': [0, 0]}]}

    def test_large_native_ticks_survive_replay_and_csv(self):
        # TRAP-09
        period = 10**18
        start = [period - 5, 9]
        end = [period - 4, 12]
        source = {**self.first, 'period': period, 'frames': [start, end, start]}
        export = {'id': 'a', 'op': 'csv', 'start': 0, 'stop': 2}
        sample = {'id': 'a', 'op': 'sample', 'step': 0, 'denominator': 2, 'numerator': 1}
        _, actually_issued, returned_csv, fraction, replay = process([source, self.publish, export, sample, self.publish])
        self.assertEqual(actually_issued['points'], [start, end, start])
        self.assertIn(f'0,{period - 5},9,0,0\n', returned_csv['csv'])
        self.assertEqual(fraction['ticks'], [f'{2 * period - 9}/2', '21/2'])
        self.assertEqual(replay, actually_issued)

    def test_two_independent_publications_comparison(self):
        second = {**self.first, 'id': 'b'}
        second_offer = {'name': 'report-b', 'winding': [0, 0]}
        second_publish = {**self.publish, 'id': 'b', 'offers': [second_offer]}
        compare = {'op': 'compare', 'id': 'a', 'other': 'b', 'start': 0, 'stop': 2}
        records = process([self.first, second, self.publish, second_publish, compare])
        self.assertEqual(records[-1]['first_only'], ['loop'])
        self.assertEqual(records[-1]['second_only'], ['report-b'])
        self.assertEqual(records[-1]['changed_frames'], [])
        self.assertEqual(records[-1]['changed_legs'], [])

    def test_empty_axis_window_survives_error(self):
        flux = {'op': 'flux', 'id': 'a', 'axis': 1, 'phase': 8, 'start': 1, 'stop': 1}
        invalid = {**flux, 'stop': 0}
        _, published, error, empty, read = process([self.first, self.publish, invalid, flux, {'op': 'read', 'id': 'a'}])
        self.assertEqual(error['error'], 'invalid-value')
        self.assertEqual(empty['net'], 0)
        self.assertEqual(empty['by_step'], [])
        self.assertEqual(read['points'], published['points'])

    def test_comparison_unknown_tape_is_atomic(self):
        comparator = {'op': 'compare', 'id': 'a', 'other': 'missing', 'start': 0, 'stop': 2}
        read = {'op': 'read', 'id': 'a'}
        _, published, no_other, real = process([self.first, self.publish, comparator, read])
        self.assertEqual(no_other['error'], 'unknown-tape')
        self.assertEqual(real['claims'], published['claims'])
        self.assertEqual(real['points'], published['points'])

    def test_inspection_keeps_tape_unpublished(self):
        source = {'id': 'a', 'op': 'source'}
        trial = {'id': 'a', 'op': 'audit', 'shifts': [[-1, 0], [1, 0]]}
        look = {'id': 'a', 'op': 'read'}
        _, failure, unchanged, not_published = process([self.first, trial, source, look])
        self.assertEqual(unchanged['frames'], self.first['frames'])
        self.assertEqual(failure['winding'], [0, 0])
        self.assertFalse(failure['valid'])
        self.assertEqual(not_published['error'], 'not-published')

    def test_bad_report_name_does_not_change_the_original_ledger(self):
        report = {'op': 'report', 'id': 'a', 'name': 'loop'}
        ledger = {'op': 'ledger', 'id': 'a'}
        requests = [self.first, self.publish, ledger, {**report, 'name': 'absent'}, report, ledger]
        _, issued, initial, missing, actual, later = process(requests)
        self.assertEqual(issued['claims'], ['loop'])
        self.assertEqual(missing['error'], 'unknown-report')
        self.assertEqual(missing['op'], 'report')
        self.assertTrue(actual['issued'])
        self.assertEqual(actual['requested_winding'], [0, 0])
        self.assertEqual(initial, later)

    def test_valid_source_width_after_unrelated_failure(self):
        bad = {**self.first, 'id': 'x', 'box': [1, 2, 1]}
        open_other = {**self.first, 'id': 'b', 'box': [3, 2, 1]}
        before = {'op': 'catalog'}
        record = {'op': 'source', 'id': 'b'}
        replies = process([self.first, before, bad, open_other, record, before])
        self.assertEqual(replies[1]['registered'], 1)
        self.assertEqual(replies[2]['error'], 'invalid-value')
        self.assertEqual(replies[3]['box'], [3, 2, 1])
        self.assertEqual(replies[4]['box'], [3, 2, 1])
        self.assertEqual([row['id'] for row in replies[5]['tapes']], ['a', 'b'])

    def test_tilted_session_previews_true_images_and_counts_planes(self):
        source = {'id': 'tilt', 'op': 'open', 'box': [16, 1, 1], 'period': 11,
                  'frames': [[0, 0], [5, 0], [0, 0]]}
        images = {'id': 'tilt', 'op': 'images', 'step': 0}
        publish = {'id': 'tilt', 'op': 'publish', 'offers': [{'name': 'closed', 'winding': [0, 0]}]}
        whole = {'id': 'tilt', 'op': 'flux', 'axis': 1, 'phase': 5, 'start': 0, 'stop': 2}
        half = {'id': 'tilt', 'op': 'flux', 'axis': 1, 'phase': 5, 'start': 0, 'stop': 1}
        replay = {'id': 'tilt', 'op': 'publish', 'offers': [{'name': 'other', 'winding': [1, 0]}]}
        _, preview, issued, flux_whole, flux_half, again = process(
            [source, images, publish, whole, half, replay])
        self.assertEqual(preview['shifts'], [[0, -4]])
        self.assertEqual(preview['distance_sq_numerator'], 3232)
        self.assertEqual(issued['points'], [[0, 0], [5, -44], [0, 0]])
        self.assertEqual(issued['claims'], ['closed'])
        self.assertEqual(flux_whole['by_step'], [-4, 4])
        self.assertEqual(flux_half['by_step'], [-4])
        self.assertEqual(flux_half['net'] + flux_whole['by_step'][1], flux_whole['net'])
        self.assertEqual(again, issued)

    def test_wide_scale_tie_previews_both_images_and_publishes_stably(self):
        period = 10**18
        source = {'id': 'wide', 'op': 'open', 'box': [10, 0, 10], 'period': period,
                  'frames': [[0, 0], [period // 2, 0], [0, 0]]}
        images = {'id': 'wide', 'op': 'images', 'step': 0}
        publish = {'id': 'wide', 'op': 'publish',
                   'offers': [{'name': 'left', 'winding': [-1, 0]}, {'name': 'stay', 'winding': [0, 0]}]}
        _, preview, issued, again = process([source, images, publish, publish])
        self.assertEqual(preview['shifts'], [[-1, 0], [0, 0]])
        self.assertEqual(issued['winding'], [-1, 0])
        self.assertEqual(issued['claims'], ['left'])
        self.assertEqual(again, issued)
