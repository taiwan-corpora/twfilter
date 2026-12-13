class Error(Exception):
    """Base class of the errors twfilter raises."""


class MissingTableError(Error):
    """A reference table is absent from the table directory."""


class InvalidTableError(Error):
    """A reference table has a row of the wrong shape."""
