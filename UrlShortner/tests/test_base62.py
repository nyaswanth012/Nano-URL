import unittest

from app.utils.base62 import Base62Encoder


class TestBase62Encoder(unittest.TestCase):
    def test_encode_decode_zero(self):
        encoded = Base62Encoder.encode(0)
        self.assertEqual("0", encoded)
        self.assertEqual(0, Base62Encoder.decode(encoded))

    def test_encode_decode_large_number(self):
        original = 99_999_999_999
        encoded = Base62Encoder.encode(original)
        self.assertEqual(original, Base62Encoder.decode(encoded))

    def test_encode_decode_consistency(self):
        for i in range(1, 5000):
            encoded = Base62Encoder.encode(i)
            self.assertEqual(i, Base62Encoder.decode(encoded))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            Base62Encoder.encode(-1)
        with self.assertRaises(ValueError):
            Base62Encoder.decode("")
        with self.assertRaises(ValueError):
            Base62Encoder.decode("abc$def")


if __name__ == "__main__":
    unittest.main()
