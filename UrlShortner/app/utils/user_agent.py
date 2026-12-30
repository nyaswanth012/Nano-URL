from typing import Optional


class UserAgentParser:
    """Lightweight parser extracting browser, OS, and device type from User-Agent headers."""

    @staticmethod
    def get_browser(user_agent: Optional[str]) -> str:
        if not user_agent:
            return "Unknown"
        ua = user_agent.lower()

        if "edge" in ua or "edg" in ua:
            return "Edge"
        if "chrome" in ua and "chromium" not in ua:
            return "Chrome"
        if "safari" in ua and "chrome" in ua:
            return "Chrome"
        if "safari" in ua and "chrome" not in ua:
            return "Safari"
        if "firefox" in ua:
            return "Firefox"
        if "opera" in ua or "opr" in ua:
            return "Opera"
        return "Other"

    @staticmethod
    def get_operating_system(user_agent: Optional[str]) -> str:
        if not user_agent:
            return "Unknown"
        ua = user_agent.lower()

        if "windows" in ua:
            return "Windows"
        if "iphone" in ua or "ipad" in ua:
            return "iOS"
        if "macintosh" in ua or "mac os" in ua:
            return "MacOS"
        if "android" in ua:
            return "Android"
        if "linux" in ua:
            return "Linux"
        return "Other"

    @staticmethod
    def get_device_type(user_agent: Optional[str]) -> str:
        if not user_agent:
            return "Unknown"
        ua = user_agent.lower()

        if "iphone" in ua or ("android" in ua and "mobile" in ua):
            return "Mobile"
        if "ipad" in ua or ("android" in ua and "mobile" not in ua):
            return "Tablet"
        return "Desktop"
