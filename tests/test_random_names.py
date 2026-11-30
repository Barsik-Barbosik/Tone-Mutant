"""Random tone names fit the instrument's character and length limits."""
import unittest

from core import Core, RANDOM_TONE_NAMES


class RandomNameTests(unittest.TestCase):
    def test_stems_and_generated_suffix_fit_tone_format(self):
        self.assertEqual(len(RANDOM_TONE_NAMES), len(set(RANDOM_TONE_NAMES)))
        self.assertTrue(all(name.isascii() and name.isalpha() and len(name) <= 6
                            for name in RANDOM_TONE_NAMES))
        for _ in range(100):
            name = Core.generate_random_word()
            self.assertIn(name[:-2], RANDOM_TONE_NAMES)
            self.assertTrue(name[-2:].isdigit())
            self.assertTrue(name.isascii() and len(name) <= 8)


if __name__ == "__main__":
    unittest.main()
