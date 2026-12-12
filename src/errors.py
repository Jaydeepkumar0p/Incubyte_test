"""Application error type. Kept free of web-framework imports so rules stay testable."""


class AppError(Exception):
    """A business-rule failure that maps to an HTTP status and a clear message."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
