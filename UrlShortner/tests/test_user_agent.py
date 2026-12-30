import unittest

from app.utils.user_agent import UserAgentParser


class TestUserAgentParser(unittest.TestCase):
    def test_unknown_when_none(self):
        self.assertEqual("Unknown", UserAgentParser.get_browser(None))
        self.assertEqual("Unknown", UserAgentParser.get_operating_system(None))
        self.assertEqual("Unknown", UserAgentParser.get_device_type(None))

    def test_windows_chrome_desktop(self):
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
        self.assertEqual("Chrome", UserAgentParser.get_browser(ua))
        self.assertEqual("Windows", UserAgentParser.get_operating_system(ua))
        self.assertEqual("Desktop", UserAgentParser.get_device_type(ua))

    def test_iphone_safari_mobile(self):
        ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Safari/604.1"
        self.assertEqual("Safari", UserAgentParser.get_browser(ua))
        self.assertEqual("iOS", UserAgentParser.get_operating_system(ua))
        self.assertEqual("Mobile", UserAgentParser.get_device_type(ua))

    def test_android_tablet(self):
        ua = "Mozilla/5.0 (Linux; Android 13; SM-T870) AppleWebKit/537.36 Edg/120.0.0.0 Safari/537.36"
        self.assertEqual("Edge", UserAgentParser.get_browser(ua))
        self.assertEqual("Android", UserAgentParser.get_operating_system(ua))
        self.assertEqual("Tablet", UserAgentParser.get_device_type(ua))


if __name__ == "__main__":
    unittest.main()
