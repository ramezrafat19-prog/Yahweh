class DuplicateRecordError(ValueError):
    pass


class RelatedRecordNotFoundError(ValueError):
    pass


class InvalidOrderError(ValueError):
    pass


class OwnershipViolationError(ValueError):
    def __init__(self) -> None:
        super().__init__("Resource not found")


class RecordHasDependenciesError(ValueError):
    pass
