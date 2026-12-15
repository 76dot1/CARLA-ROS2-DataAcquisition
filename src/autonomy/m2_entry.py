"""Offline Entry evidence checks. Never feeds GT metrics to localization/control."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from .shadow_robustness import check_gates
from .types import finite

FROZEN_SHA256 = 'fffc8a598ccaa418ceac958fd524beb4ad36646218dfa6ddfc21bc5c3b5ee044'


@dataclass(frozen=True)
class EntryAssessment:
    passed: bool
    checks: tuple[tuple[str, bool], ...]
    reasons: tuple[str, ...]
    profile: str
    gate_sha256: str
    scope: str = 'ENTRY_EVIDENCE_ONLY; Completion NOT_RUN; live actuation not authorized'


def load_frozen(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != FROZEN_SHA256:
        raise ValueError('Frozen B2 thresholds/metadata changed')
    return json.loads(raw)


def _finite_tree(value):
    if isinstance(value, dict):return all(_finite_tree(v) for v in value.values())
    if isinstance(value, list):return all(_finite_tree(v) for v in value)
    if type(value) in (int, float):return finite(value)
    return True


def assess_entry(frozen_path, metrics_path, *, profile='N0'):
    """Read saved aggregate validation evidence, not a live GT control input.

    B2 check_gates is reused without changing any thresholds. C4 admits N1
    with its own matching holdout evidence; N2 remains excluded.
    """
    checks = {}; reasons = []
    try:
        frozen = load_frozen(frozen_path)
        metric = json.loads(Path(metrics_path).read_text(encoding='utf-8'))
        if not _finite_tree(metric):raise ValueError('Non-finite evidence')
        if profile not in ('N0', 'N1') or metric['noise']['profile'] != profile:
            raise ValueError('N0/N1 matching holdout profile required; N2 excluded')
        if metric['noise']['seed'] not in frozen['holdout_seeds']:
            raise ValueError('Independent holdout evidence required')
        if metric['gate_sha256'] != FROZEN_SHA256:
            raise ValueError('Evidence uses different gates')
        if type(metric['row_count']) is not int or metric['row_count'] < 2:
            raise ValueError('Missing evidence samples')
        required = {'duplicate', 'out_of_order', 'missing', 'callback_error'}
        if not required <= set(metric['raw_counts']):raise ValueError('Missing contract counts')
        for field in ('horizontal_position', 'heading_abs_rad', 'state_age_s'):
            d = metric[field]
            if d['count'] < 1 or any(d[k] < 0 for k in ('mean','min','max','p95','rmse')):
                raise ValueError('Invalid distribution')
        speed = metric['speed']['2D']
        if speed['all']['count'] < 1 or any(speed['all'][k] < 0 for k in ('mae','p95','max_abs')):
            raise ValueError('Invalid speed distribution')
        if not set(speed['phases']) & {'stationary','endpoint_stop'}:
            raise ValueError('Missing stopped-speed evidence')
        if not 0 <= metric['ready_ratio'] <= 1:raise ValueError('Invalid READY ratio')
        checks = check_gates(metric, frozen)['checks']
        reasons.extend(name for name, passed in checks.items() if not passed)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        reasons.append(f'{type(exc).__name__}: {exc}')
    return EntryAssessment(bool(checks) and not reasons, tuple(checks.items()),
                           tuple(reasons), profile, FROZEN_SHA256)
