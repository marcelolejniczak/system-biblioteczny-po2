class CirculationError(Exception):
    """Base exception for all circulation app errors."""


class LoanServiceError(CirculationError):
    """Base error for loan service failures."""


class InvalidDueDateError(LoanServiceError):
    """Raised when a loan period or due date is invalid."""


class CopyUnavailableError(LoanServiceError):
    """Raised when a copy cannot be loaned out."""


class UnpaidFineError(LoanServiceError):
    """Raised when a user with unpaid fines tries to borrow a book."""


class OverdueLoanError(LoanServiceError):
    """Raised when a user with overdue unreturned loans tries to borrow a book."""


class LoanNotFoundError(LoanServiceError):
    """Raised when a loan does not exist."""


class LoanAlreadyReturnedError(LoanServiceError):
    """Raised when trying to return a loan that was already returned."""


class InvalidReturnDateError(LoanServiceError):
    """Raised when a return timestamp precedes the borrow timestamp."""


class FineServiceError(CirculationError):
    """Base error for fine service failures."""


class FineNotFoundError(FineServiceError):
    """Raised when a fine does not exist."""


class FineAlreadyPaidError(FineServiceError):
    """Raised when trying to pay a fine that is already paid."""
