import socket
import unittest

from monitor import Monitor, check_tcp, run_check


class MonitorTests(unittest.TestCase):
    def test_down_only_after_threshold_and_only_once(self):
        monitor = Monitor(threshold=3)
        events = [monitor.record("r1", False) for _ in range(5)]
        self.assertEqual(events, [None, None, "DOWN", None, None])

    def test_recovery(self):
        monitor = Monitor(threshold=1)
        monitor.record("r1", False)
        self.assertEqual(monitor.record("r1", True), "RECOVERED")
        self.assertIsNone(monitor.record("r1", True))

    def test_success_resets_failure_count(self):
        monitor = Monitor(threshold=2)
        monitor.record("r1", False)
        monitor.record("r1", True)
        self.assertIsNone(monitor.record("r1", False))

    def test_tcp_open_and_closed(self):
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        self.assertTrue(check_tcp("127.0.0.1", port))
        server.close()
        self.assertFalse(check_tcp("127.0.0.1", port))

    def test_unknown_type(self):
        with self.assertRaises(ValueError):
            run_check({"type": "smtp", "host": "x"})


if __name__ == "__main__":
    unittest.main()
