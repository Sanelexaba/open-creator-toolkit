import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from continuity import validate

ROOT = Path(__file__).resolve().parents[1]


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT / 'examples/episode.json').read_text())

    def codes(self):
        return {f['code'] for f in validate(self.plan)}

    def test_valid(self):
        self.assertEqual(validate(self.plan), [])

    def test_mismatch(self):
        self.plan['scenes'][1]['cast'][0]['observed_traits']['hair'] = 'long blond'
        self.assertIn('CONTINUITY_MISMATCH', self.codes())

    def test_missing_observation(self):
        del self.plan['scenes'][0]['cast'][0]['observed_traits']['hair']
        self.assertEqual(validate(self.plan)[0]['severity'], 'warning')
        self.assertIn('UNVERIFIED_TRAIT', self.codes())

    def test_unknown_character(self):
        self.plan['scenes'][0]['cast'][0]['character_id'] = 'stranger'
        self.assertIn('UNKNOWN_CHARACTER', self.codes())

    def test_duplicate_scene(self):
        self.plan['scenes'].append(copy.deepcopy(self.plan['scenes'][0]))
        self.assertIn('DUPLICATE_SCENE', self.codes())

    def test_duplicate_cast(self):
        self.plan['scenes'][0]['cast'] *= 2
        self.assertIn('DUPLICATE_CAST', self.codes())

    def test_runtime_range(self):
        self.plan['scenes'][0]['duration_seconds'] = 100
        self.assertIn('RUNTIME_OUT_OF_RANGE', self.codes())

    def test_boolean_duration(self):
        self.plan['scenes'][0]['duration_seconds'] = True
        self.assertIn('INVALID_DURATION', self.codes())

    def test_bad_input(self):
        self.assertEqual(validate([])[0]['code'], 'INVALID_PLAN')
        self.plan['scenes'] = [None]
        self.assertIn('INVALID_SCENE', self.codes())

    def test_invalid_trait_type(self):
        self.plan['characters']['inventor']['locked_traits'] = []
        self.assertIn('INVALID_TRAITS', self.codes())

    def test_cli_exit_status(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'plan.json'
            p.write_text(json.dumps(self.plan))
            command = [sys.executable, str(ROOT / 'continuity.py'), str(p), '--json']
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
            del self.plan['scenes'][0]['cast'][0]['observed_traits']['hair']
            p.write_text(json.dumps(self.plan))
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(command + ['--strict'], capture_output=True).returncode, 1)
            p.write_text('broken JSON')
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)


if __name__ == '__main__':
    unittest.main()
