import sys

from .console.wire import serve


if __name__ == '__main__':
    serve(sys.stdin.buffer, sys.stdout)
