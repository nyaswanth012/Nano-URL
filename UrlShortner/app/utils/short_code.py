import secrets
from typing import Optional

from app.utils.base62 import Base62Encoder
from app.utils.snowflake import SnowflakeIdGenerator


class ShortCodeGenerator:
    """
    Generates short code identifiers.
    Supports cryptographically secure random 6-char Base62 codes (collision check required)
    and Snowflake ID Base62-encoded fallback codes (unique without DB checks).
    """

    ALPHABET = Base62Encoder.ALPHABET
    CODE_LENGTH = 6

    def __init__(self, snowflake_generator: Optional[SnowflakeIdGenerator] = None):
        self._snowflake = snowflake_generator or SnowflakeIdGenerator()

    def generate_random_code(self) -> str:
        """Generate a cryptographically secure 6-character Base62 code."""
        return "".join(secrets.choice(self.ALPHABET) for _ in range(self.CODE_LENGTH))

    def generate_id_based_code(self) -> str:
        """Generate a unique Base62 short code from a Snowflake ID."""
        return Base62Encoder.encode(self._snowflake.next_id())
