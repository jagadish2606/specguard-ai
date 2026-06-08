"""App-specific errors that the API layer translates into proper HTTP responses."""


class SpecGuardError(Exception):
    """Catch-all base so route handlers can trap "any SpecGuard error" in one except."""


class UnsupportedFileTypeError(SpecGuardError):
    """The uploaded file isn't a PDF, DOCX, or TXT — we don't know how to read it."""


class TextExtractionError(SpecGuardError):
    """We recognized the file type but couldn't actually pull text out of it."""


class AgentExecutionError(SpecGuardError):
    """The model call failed, or came back with something we couldn't parse/validate."""
