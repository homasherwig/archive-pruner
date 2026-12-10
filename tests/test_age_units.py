import unittest

from src.pruner import AgeFormatError, parse_age


class AgeUnitTest(unittest.TestCase):
    def test_week_conversion(self):
        self.assertEqual(parse_age("2w"), 1209600)

    def test_whitespace_and_case(self):
        self.assertEqual(parse_age(" 7D "), 604800)

    def test_empty_string_rejected(self):
        with self.assertRaises(AgeFormatError):
            parse_age("")
