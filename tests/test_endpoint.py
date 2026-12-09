import json
from pathlib import Path
import selectors
import subprocess
import sys
import unittest

from celltrack.console.frames import MAX_BYTES


ROOT = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, '-B', '-m', 'celltrack']


def encode(request):
    return (json.dumps(request, ensure_ascii=False) + '\n').encode()


def invoke(body):
    result = subprocess.run(COMMAND, input=body, cwd=ROOT, capture_output=True, check=True, timeout=6)
    return [json.loads(line) for line in result.stdout.splitlines()]


class TestEndpoint(unittest.TestCase):
    def setUp(self):
        self.source = {'id': '北', 'op': 'open', 'box': [9, 0, 9], 'period': 30,
                       'frames': [[0, 0], [3, 2], [0, 0]]}
        self.lookup = {'op': 'source', 'id': '北'}

    def test_blank_input_and_final_record_without_newline(self):
        data = b'\n \t\n' + encode(self.source) + encode(self.lookup).rstrip(b'\n')
        opened, observed = invoke(data)
        self.assertEqual(opened['id'], '北')
        self.assertEqual(observed['frames'], self.source['frames'])

    def test_oversize_line_recovers_bounded_memory(self):
        immediately_after = encode(self.lookup)
        body = encode(self.source) + b'[' + b'9' * (MAX_BYTES * 3) + b']\n' + immediately_after
        _, error, observed = invoke(body)
        self.assertEqual(error['error'], 'line-too-long')
        self.assertEqual(error['bytes'], 3 * MAX_BYTES + 3)
        self.assertEqual(error['line'], 2)
        self.assertEqual(observed['period'], 30)

    def test_line_at_byte_limit_is_accepted(self):
        request = b'{"op":"catalog"}'
        line = request + b' ' * (MAX_BYTES - len(request) - 1) + b'\n'
        (only,) = invoke(line)
        self.assertEqual(only, {'op': 'catalog', 'tapes': [], 'next': None, 'registered': 0, 'published': 0})

    def test_invalid_json_forms_do_not_poison_following_records(self):
        invalid = [b'{"op":"catalog","op":"open"}\n', b'{"op":Infinity}\n', b'\xff\n', b'[{\n']
        lines = invoke(b''.join(invalid) + encode(self.source))
        self.assertEqual([row['error'] for row in lines[:-1]], ['invalid-json'] * 4)
        self.assertEqual([row['line'] for row in lines[:-1]], [1, 2, 3, 4])
        self.assertEqual(lines[-1]['id'], '北')

    def test_split_multibyte_live_requests(self):
        data = encode(self.source)
        split = data.index('北'.encode()) + 1
        with subprocess.Popen(COMMAND, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            try:
                child.stdin.write(data[:split])
                child.stdin.flush()
                with selectors.DefaultSelector() as reader:
                    reader.register(child.stdout, selectors.EVENT_READ)
                    self.assertFalse(reader.select(0.05))
                    child.stdin.write(data[split:])
                    child.stdin.flush()
                    self.assertTrue(reader.select(3.0))
                    self.assertEqual(json.loads(child.stdout.readline())['id'], '北')
                    child.stdin.write(encode(self.lookup))
                    child.stdin.flush()
                    self.assertTrue(reader.select(3.0))
                    self.assertEqual(json.loads(child.stdout.readline())['frames'], self.source['frames'])
            finally:
                child.stdin.close()
                child.wait(timeout=4)

    def test_structured_request_error_carries_actual_identity(self):
        absent, extra = invoke(encode(self.lookup) + encode({**self.lookup, 'unexpected': 7}))
        self.assertEqual(absent['error'], 'unknown-tape')
        self.assertEqual(extra['error'], 'unexpected-field')
        self.assertEqual(absent['id'], '北')
        self.assertEqual(extra['op'], 'source')
