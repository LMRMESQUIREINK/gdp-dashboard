import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ablation import zeroed


class TestZeroedRestoresExactly(unittest.TestCase):
    def test_whole_entry_zeroed_and_restored(self):
        params = {"w": [2.0, 0.5], "bias": [-1.0]}
        with zeroed(params, ["w"]):
            self.assertEqual(params["w"], [0.0, 0.0])
            self.assertEqual(params["bias"], [-1.0])
        self.assertEqual(params["w"], [2.0, 0.5])

    def test_single_index_zeroed_and_restored(self):
        params = {"w": [2.0, 0.5]}
        with zeroed(params, [("w", 0)]):
            self.assertEqual(params["w"], [0.0, 0.5])
        self.assertEqual(params["w"], [2.0, 0.5])

    def test_mixed_targets_in_one_block(self):
        params = {"w": [2.0, 0.5], "bias": [-1.0]}
        with zeroed(params, [("w", 1), "bias"]):
            self.assertEqual(params["w"], [2.0, 0.0])
            self.assertEqual(params["bias"], [0.0])
        self.assertEqual(params["w"], [2.0, 0.5])
        self.assertEqual(params["bias"], [-1.0])

    def test_restores_exactly_even_if_block_raises(self):
        params = {"w": [2.0, 0.5]}
        with self.assertRaises(RuntimeError):
            with zeroed(params, ["w"]):
                self.assertEqual(params["w"], [0.0, 0.0])
                raise RuntimeError("boom")
        self.assertEqual(params["w"], [2.0, 0.5])

    def test_nested_zeroed_blocks_restore_in_order(self):
        params = {"w": [2.0, 0.5], "bias": [-1.0]}
        with zeroed(params, ["w"]):
            with zeroed(params, ["bias"]):
                self.assertEqual(params["w"], [0.0, 0.0])
                self.assertEqual(params["bias"], [0.0])
            self.assertEqual(params["bias"], [-1.0])
            self.assertEqual(params["w"], [0.0, 0.0])
        self.assertEqual(params["w"], [2.0, 0.5])
        self.assertEqual(params["bias"], [-1.0])

    def test_unknown_parameter_name_raises(self):
        params = {"w": [2.0, 0.5]}
        with self.assertRaises(KeyError):
            with zeroed(params, ["ghost"]):
                pass

    def test_restoring_does_not_alias_the_saved_list(self):
        # Restoring a whole entry must copy values back in, not hand the
        # live list a reference to the save buffer -- otherwise a later
        # mutation of params["w"] would corrupt what "restored" meant.
        params = {"w": [2.0, 0.5]}
        with zeroed(params, ["w"]):
            pass
        params["w"][0] = 99.0
        with zeroed(params, ["w"]):
            pass
        self.assertEqual(params["w"], [99.0, 0.5])


if __name__ == "__main__":
    unittest.main()
