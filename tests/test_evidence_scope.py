import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from evidence_scope import audit_protection, split_protection


class EvidenceScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.historical = {}
        for name in ('src/provider.py', 'config/noise.json', 'results/old/raw.json',
                     'results/old/src/log.py', 'docs/report.md'):
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b'original')
            self.historical[name] = hashlib.sha256(p.read_bytes()).hexdigest()

    def test_partition_preserves_all_original_hashes(self):
        raw, code = split_protection(self.root, self.historical)
        self.assertEqual({**raw, **code}, self.historical)
        self.assertEqual(set(code), {'src/provider.py', 'config/noise.json'})
        self.assertIn('results/old/src/log.py', raw)

    def test_authorized_development_still_reported_and_execution_locked(self):
        name = 'src/provider.py'
        (self.root / name).write_bytes(b'authorized')
        execution = {name: hashlib.sha256((self.root / name).read_bytes()).hexdigest()}
        result = audit_protection(self.root, self.historical, execution)
        self.assertTrue(result['passed'])
        self.assertEqual(result['historical_development_changed'], [name])
        (self.root / name).write_bytes(b'after freeze')
        result = audit_protection(self.root, self.historical, execution)
        self.assertFalse(result['passed'])
        self.assertEqual(result['execution_changed'], [name])

    def test_raw_mutation_and_missing_are_failures(self):
        name = 'results/old/raw.json'
        (self.root / name).write_bytes(b'corrupt')
        self.assertEqual(audit_protection(self.root, self.historical, {})['evidence_changed'], [name])
        (self.root / name).unlink()
        self.assertFalse(audit_protection(self.root, self.historical, {})['passed'])

    def test_windows_separator_and_unknown_paths_protected(self):
        hashes = {k.replace('/', '\\'): v for k, v in self.historical.items()}
        self.assertTrue(audit_protection(self.root, hashes, {})['passed'])
        with self.assertRaises(ValueError):
            split_protection(self.root, {'../outside': 'not-a-digest'})
