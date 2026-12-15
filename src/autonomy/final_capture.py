"""Final-drain accounting; no simulator imports or driving decisions."""
from pathlib import Path

from .capture_evidence import validate_png

CAPTURE_BUDGET_BYTES = 200 * 1024**2


class CaptureLedger:
    """Record byte lengths at completed image commits, not at final directory scan."""
    def __init__(self):
        self._entries = []
        self._bytes = 0

    def record_completed(self, path, item):
        if any(e['file'] == item['file'] for e in self._entries):
            raise ValueError('Duplicate capture ledger entry')
        # The caller has validated this PNG inside its deferred-interrupt boundary.
        size = len(Path(path).read_bytes())
        entry = dict(item, bytes=size)
        self._entries.append(entry)
        self._bytes += size

    def snapshot(self):
        return dict(bytes=self._bytes, file_count=len(self._entries),
                    entries=[dict(e) for e in self._entries])


def audit_final_capture(folder, inventory, ledger, *, last_frame=None,
                        require_final_frame=False, budget=CAPTURE_BUDGET_BYTES):
    """Compare independent commit records, inventory lookup and directory enumeration.

    Historical ledger replay must be labelled reconstructed by its caller. It is
    not a retroactive claim that a live commit ledger was measured in that run.
    """
    folder = Path(folder)
    files = list(folder.glob('*.png'))
    names = [i['file'] for i in inventory]
    entries = ledger['entries']
    ledger_names = [i['file'] for i in entries]
    if not names or any(Path(n).name != n or n != f"{i['frame']:08d}.png"
                        for n, i in zip(names, inventory)):
        raise ValueError('Invalid or empty capture inventory')
    if (len(names) != len(set(names)) or len(ledger_names) != len(set(ledger_names))
            or names != ledger_names or set(names) != {p.name for p in files}):
        raise ValueError('Capture inventory/ledger/files not one-to-one')
    for item, entry in zip(inventory, entries):
        if any(entry.get(k) != item.get(k) for k in ('file', 'frame', 'simulation_seconds')):
            raise ValueError('Capture ledger metadata mismatch')
        validate_png(folder/item['file'])
        if type(entry['bytes']) is not int or entry['bytes'] <= 0:
            raise ValueError('Invalid capture ledger byte count')
        if entry['bytes'] != (folder/item['file']).stat().st_size:
            raise ValueError('Capture ledger/file byte mismatch')
    inventory_bytes = sum((folder/i['file']).stat().st_size for i in inventory)
    png_bytes = sum(p.stat().st_size for p in files)
    entry_bytes = sum(i['bytes'] for i in entries)
    if (type(ledger['bytes']) is not int or type(ledger['file_count']) is not int
            or ledger['file_count'] != len(inventory)
            or not ledger['bytes'] == entry_bytes == inventory_bytes == png_bytes):
        raise ValueError('Final capture totals inconsistent')
    if last_frame is not None and any(i['frame'] > last_frame for i in inventory):
        raise ValueError('Capture frame after termination')
    if require_final_frame and (last_frame is None or last_frame not in [i['frame'] for i in inventory]):
        raise ValueError('Termination frame capture missing')
    if ledger['bytes'] > budget:
        raise ValueError('Final capture budget exceeded')
    return dict(status='PASS', final_capture_bytes=ledger['bytes'],
                final_capture_file_count=ledger['file_count'],
                subsystem_counter_bytes=ledger['bytes'], ledger_entry_bytes=entry_bytes,
                inventory_bytes=inventory_bytes, actual_png_bytes=png_bytes,
                budget_bytes=budget, budget_pass=True,
                post_termination_frame_count=0 if last_frame is not None else None,
                termination_frame_included=last_frame in [i['frame'] for i in inventory])


def finalize_capture(adapter, folder, result, *, last_frame=None):
    """Called ONLY after final drain. Preserve measured totals even on audit failure."""
    ledger = adapter.capture_ledger_snapshot()
    result['capture_ledger'] = ledger
    result['final_capture_bytes'] = ledger['bytes']
    result['final_capture_file_count'] = ledger['file_count']
    result['capture_counter_origin'] = 'LIVE_COMPLETED_IMAGE_COMMITS'
    result['final_capture'] = {'status': 'FAIL'}
    value = audit_final_capture(folder, result['images'], ledger, last_frame=last_frame)
    result['final_capture'] = value
    return value


def reconstruct_historical_ledger(folder, inventory):
    """Replay immutable completed files in inventory order; never edit originals."""
    ledger = CaptureLedger()
    for item in inventory:
        if Path(item['file']).name != item['file']:
            raise ValueError('Invalid historical inventory path')
        path = Path(folder)/item['file']
        validate_png(path)
        ledger.record_completed(path, item)
    return ledger.snapshot()
