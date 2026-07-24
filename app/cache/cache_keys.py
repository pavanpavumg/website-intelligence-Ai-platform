import hashlib


class CacheKeys:

    @staticmethod
    def snapshot(
        url: str,
    ) -> str:

        return (
            "snapshot:"
            + hashlib.sha256(
                url.encode()
            ).hexdigest()
        )

    @staticmethod
    def crawl(
        url: str,
    ) -> str:

        return (
            "crawl:"
            + hashlib.sha256(
                url.encode()
            ).hexdigest()
        )

    @staticmethod
    def report(
        report_id: str,
    ) -> str:

        return f"report:{report_id}"

    @staticmethod
    def ai(
        prompt: str,
    ) -> str:

        return (
            "ai:"
            + hashlib.sha256(
                prompt.encode()
            ).hexdigest()
        )
