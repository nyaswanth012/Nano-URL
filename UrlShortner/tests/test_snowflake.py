import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from app.utils.snowflake import SnowflakeIdGenerator


class TestSnowflakeIdGenerator(unittest.TestCase):
    def test_next_id_uniqueness_single_threaded(self):
        generator = SnowflakeIdGenerator(worker_id=1, datacenter_id=1)
        total_ids = 10_000
        ids = {generator.next_id() for _ in range(total_ids)}
        self.assertEqual(total_ids, len(ids))

    def test_next_id_uniqueness_multi_threaded(self):
        generator = SnowflakeIdGenerator(worker_id=1, datacenter_id=1)
        thread_count = 20
        ids_per_thread = 500
        total_ids = thread_count * ids_per_thread

        ids = set()
        lock = threading.Lock()

        def worker():
            local_ids = [generator.next_id() for _ in range(ids_per_thread)]
            with lock:
                ids.update(local_ids)

        with ThreadPoolExecutor(max_workers=thread_count) as executor:
            futures = [executor.submit(worker) for _ in range(thread_count)]
            for future in futures:
                future.result()

        self.assertEqual(total_ids, len(ids))

    def test_invalid_node_ids(self):
        with self.assertRaises(ValueError):
            SnowflakeIdGenerator(worker_id=32, datacenter_id=1)
        with self.assertRaises(ValueError):
            SnowflakeIdGenerator(worker_id=1, datacenter_id=-1)


if __name__ == "__main__":
    unittest.main()
