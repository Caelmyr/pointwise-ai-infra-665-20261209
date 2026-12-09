class RequestError(ValueError):
    """A rejected request that leaves the registered tape and edition intact."""

    def __init__(self, code: str, detail: str):
        self.code = code
        super().__init__(detail)
