class Base62Encoder:
    """Utility class for converting base-10 integers to Base62 strings and vice versa."""

    ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    BASE = len(ALPHABET)

    @classmethod
    def encode(cls, number: int) -> str:
        """Encode a non-negative integer into a Base62 string."""
        if number < 0:
            raise ValueError("Number must be non-negative")
        if number == 0:
            return cls.ALPHABET[0]

        chars = []
        temp = number
        while temp > 0:
            chars.append(cls.ALPHABET[temp % cls.BASE])
            temp //= cls.BASE
        chars.reverse()
        return "".join(chars)

    @classmethod
    def decode(cls, value: str) -> int:
        """Decode a Base62 string back into a base-10 integer."""
        if not value:
            raise ValueError("Input string must not be empty")
        number = 0
        for ch in value:
            idx = cls.ALPHABET.find(ch)
            if idx == -1:
                raise ValueError(f"Invalid Base62 character: {ch!r}")
            number = number * cls.BASE + idx
        return number
