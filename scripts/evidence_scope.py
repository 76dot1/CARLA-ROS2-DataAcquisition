"""Offline evidence protection, separate from live source/checkpoint tracking."""
import hashlib
from pathlib import Path


def split_protection(root, historical):
    """Keep every recorded hash; classify live code without excusing its changes.

    Only top-level source/config trees are mutable. Unknown paths remain
    evidence-protected. No digest is refreshed to the current file contents.
    """
    root = Path(root).resolve()
    evidence, development = {}, {}
    for name, digest in historical.items():
        path = Path(name.replace('\\', '/'))
        path = (root / path).resolve() if not path.is_absolute() else path.resolve()
        relative = path.relative_to(root)  # Reject paths outside this project.
        bucket = development if relative.parts[0] in ('src', 'scripts', 'config', 'tests') else evidence
        bucket[name] = digest
    return evidence, development


def changed_hashes(root, expected):
    changed = []
    for name, digest in expected.items():
        path = Path(root) / name.replace('\\', '/')
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            changed.append(name)
    return changed


def audit_protection(root, historical, execution):
    evidence, development = split_protection(root, historical)
    raw_changed = changed_hashes(root, evidence)
    code_changed = changed_hashes(root, execution)
    return dict(evidence_count=len(evidence), development_count=len(development),
                evidence_changed=raw_changed,
                historical_development_changed=changed_hashes(root, development),
                execution_changed=code_changed,
                passed=not raw_changed and not code_changed)
