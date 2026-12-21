import importlib.util
import unittest
from pathlib import Path

_path = Path(__file__).parents[1] / "custom_components" / "pool_chemistry" / "chemistry.py"
_spec = importlib.util.spec_from_file_location("chemistry", _path)
chemistry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chemistry)


class CsiTest(unittest.TestCase):
    def test_typical_pool(self):
        # carbonate alkalinity 80 - 40*0.3877/(1+10^-0.67) = 67.22
        # 7.5 + 0.72 + (log10(300)-0.4) + log10(67.22) - 12.1 = 0.0246
        self.assertAlmostEqual(chemistry.calculate_csi(7.5, 86, 300, 80, 40), 0.02, places=2)

    def test_missing_input(self):
        self.assertIsNone(chemistry.calculate_csi(7.5, None, 300, 80, 40))

    def test_zero_cya_is_valid(self):
        self.assertIsNotNone(chemistry.calculate_csi(7.5, 80, 300, 80, 0))

    def test_no_carbonate_alkalinity(self):
        self.assertIsNone(chemistry.calculate_csi(7.5, 80, 300, 20, 200))

    def test_temperature_factor(self):
        self.assertEqual(chemistry.temperature_factor(0), 0.0)
        self.assertAlmostEqual(chemistry.temperature_factor(80), 0.65)
        self.assertEqual(chemistry.temperature_factor(130), 0.9)


if __name__ == "__main__":
    unittest.main()
