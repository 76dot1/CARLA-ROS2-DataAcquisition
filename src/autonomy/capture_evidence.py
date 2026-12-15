"""PNG integrity and a one-image Ctrl+C boundary; no simulator imports."""
from contextlib import contextmanager
import signal
import struct
import zlib


@contextmanager
def defer_capture_interrupt():
    """Finish one file/inventory update, then propagate Ctrl+C to the runner.

    Used only by the main-thread capture writer. This is not protection from
    process termination, power loss, or an indefinitely blocked filesystem.
    """
    pending = False

    def defer(signum, frame):
        nonlocal pending
        pending = True

    previous = signal.signal(signal.SIGINT, defer)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)
    if pending:
        raise KeyboardInterrupt('Ctrl+C after capture inventory commit')


def validate_png(path):
    """Require a complete 640x360, 8-bit RGB/RGBA PNG, including payload CRCs."""
    data = path.read_bytes()
    error = 'Invalid or incomplete 640x360 PNG evidence'
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(error)
    offset, chunks, payload, channels = 8, [], [], None
    while offset + 12 <= len(data):
        size = int.from_bytes(data[offset:offset+4], 'big')
        end = offset + 12 + size
        if end > len(data):
            raise ValueError(error)
        kind = data[offset+4:offset+8]
        body = data[offset+8:end-4]
        if zlib.crc32(kind + body) != int.from_bytes(data[end-4:end], 'big'):
            raise ValueError(error)
        if not chunks and kind != b'IHDR':
            raise ValueError(error)
        if kind == b'IHDR':
            if chunks or len(body) != 13:
                raise ValueError(error)
            width, height, depth, color, compression, filtering, interlace = struct.unpack('!2I5B', body)
            if (width, height, depth, compression, filtering, interlace) != (640, 360, 8, 0, 0, 0):
                raise ValueError(error)
            channels = {2: 3, 6: 4}.get(color)
            if channels is None:
                raise ValueError(error)
        if kind == b'IDAT':
            payload.append(body)
        chunks.append(kind)
        offset = end
        if kind == b'IEND':
            if body:
                raise ValueError(error)
            break
    if not chunks or chunks[-1] != b'IEND' or offset != len(data) or not payload:
        raise ValueError(error)
    expected = 360 * (1 + 640 * channels)
    decoder = zlib.decompressobj()
    try:
        pixels = decoder.decompress(b''.join(payload), expected + 1)
    except zlib.error as exc:
        raise ValueError(error) from exc
    if (len(pixels) != expected or not decoder.eof or decoder.unused_data
            or decoder.unconsumed_tail or any(pixels[i] > 4 for i in range(0, expected, 1 + 640 * channels))):
        raise ValueError(error)
