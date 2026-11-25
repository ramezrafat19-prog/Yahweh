class DuplicateRecordError(ValueError):
    pass


class RelatedRecordNotFoundError(ValueError):
    pass


class RecordHasDependenciesError(ValueError):
    pass
