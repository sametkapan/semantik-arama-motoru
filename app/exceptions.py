"""Uygulamaya özel hata (istisna) sınıfları.

Her hata kendi HTTP durum kodunu taşır. API katmanı bu hataları yakalayıp
kullanıcıya anlaşılır bir JSON mesajı döndürür (bkz. app/main.py).
"""


class AppError(Exception):
    """Tüm uygulama hatalarının temel sınıfı."""

    status_code: int = 400
    code: str = "app_error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class UnsupportedFileTypeError(AppError):
    status_code = 415
    code = "unsupported_file_type"


class FileTooLargeError(AppError):
    status_code = 413
    code = "file_too_large"


class EmptyDocumentError(AppError):
    status_code = 422
    code = "empty_document"


class ExtractionError(AppError):
    """Dosya bozuksa veya okunamıyorsa."""

    status_code = 422
    code = "extraction_failed"


class DuplicateDocumentError(AppError):
    status_code = 409
    code = "duplicate_document"


class DocumentNotFoundError(AppError):
    status_code = 404
    code = "document_not_found"


class InvalidQueryError(AppError):
    status_code = 422
    code = "invalid_query"
