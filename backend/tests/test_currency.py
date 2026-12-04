import unittest

from backend.collection_import import parse_price
from backend.services.price.utils import _to_aud


class ParsePriceTest(unittest.TestCase):
    def test_currency_marks_are_ignored(self):
        for text in ("$12.50", "A$12.50", "AU$ 12.50", "€12,50", "12.50"):
            self.assertEqual(parse_price(text), 12.5, text)

    def test_thousands_separator_or_decimal_comma(self):
        self.assertEqual(parse_price("$1,234.50"), 1234.5)
        self.assertEqual(parse_price("1234,5"), 1234.5)

    def test_empty_or_zero_is_no_price(self):
        for text in ("", "  ", None, "$0.00", "free"):
            self.assertIsNone(parse_price(text), text)


class ToAudTest(unittest.TestCase):
    def test_us_prices_are_converted_to_cents(self):
        self.assertEqual(_to_aud(20, 1.4996), 29.99)
        self.assertIsNone(_to_aud(None, 1.5))


if __name__ == "__main__":
    unittest.main()
