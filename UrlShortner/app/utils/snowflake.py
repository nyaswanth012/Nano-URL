import threading
import time


class SnowflakeIdGenerator:
    """
    Thread-safe distributed unique ID generator based on Twitter's Snowflake algorithm.

    64-bit positive integer layout:
    - 1 bit: unused (always 0)
    - 41 bits: timestamp in ms since custom epoch (June 10, 2024)
    - 5 bits: datacenter ID (0..31)
    - 5 bits: worker ID (0..31)
    - 12 bits: per-millisecond sequence number (0..4095)
    """

    EPOCH = 1718000000000  # June 10, 2024 in ms
    WORKER_ID_BITS = 5
    DATACENTER_ID_BITS = 5
    SEQUENCE_BITS = 12

    MAX_WORKER_ID = (1 << WORKER_ID_BITS) - 1
    MAX_DATACENTER_ID = (1 << DATACENTER_ID_BITS) - 1
    SEQUENCE_MASK = (1 << SEQUENCE_BITS) - 1

    WORKER_ID_SHIFT = SEQUENCE_BITS
    DATACENTER_ID_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS
    TIMESTAMP_LEFT_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS + DATACENTER_ID_BITS

    def __init__(self, worker_id: int = 1, datacenter_id: int = 1):
        if not (0 <= worker_id <= self.MAX_WORKER_ID):
            raise ValueError(
                f"Worker Id can't be greater than {self.MAX_WORKER_ID} or less than 0"
            )
        if not (0 <= datacenter_id <= self.MAX_DATACENTER_ID):
            raise ValueError(
                f"Datacenter Id can't be greater than {self.MAX_DATACENTER_ID} or less than 0"
            )
        self.worker_id = worker_id
        self.datacenter_id = datacenter_id
        self._last_timestamp = -1
        self._sequence = 0
        self._lock = threading.Lock()

    def next_id(self) -> int:
        """Generate the next unique 64-bit Snowflake ID in a thread-safe manner."""
        with self._lock:
            timestamp = self._current_millis()

            if timestamp < self._last_timestamp:
                diff = self._last_timestamp - timestamp
                raise RuntimeError(
                    f"Clock moved backwards. Refusing to generate id for {diff} milliseconds"
                )

            if self._last_timestamp == timestamp:
                self._sequence = (self._sequence + 1) & self.SEQUENCE_MASK
                if self._sequence == 0:
                    timestamp = self._wait_next_millis(self._last_timestamp)
            else:
                self._sequence = 0

            self._last_timestamp = timestamp

            return (
                ((timestamp - self.EPOCH) << self.TIMESTAMP_LEFT_SHIFT)
                | (self.datacenter_id << self.DATACENTER_ID_SHIFT)
                | (self.worker_id << self.WORKER_ID_SHIFT)
                | self._sequence
            )

    def _wait_next_millis(self, last_timestamp: int) -> int:
        timestamp = self._current_millis()
        while timestamp <= last_timestamp:
            timestamp = self._current_millis()
        return timestamp

    @staticmethod
    def _current_millis() -> int:
        return int(time.time() * 1000)
