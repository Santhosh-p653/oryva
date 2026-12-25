"""Errors raised by the Sarvam layer.

Messages carry only the status code, the provider error code and the request id.
They never include the API key, the prompt, or the raw provider body.
Use `public_message` for anything shown to a user.
"""

from __future__ import annotations


class SarvamError(Exception):
    retryable = False
    public_message = "The AI service could not complete the request. Please try again."

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        request_id: str | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.request_id = request_id
        self.retry_after = retry_after


class SarvamAuthError(SarvamError):
    """401 or 403: the key is missing, wrong or revoked."""

    public_message = "The AI service is not set up correctly. Please contact support."


class SarvamInsufficientCreditsError(SarvamError):
    """402: no credits left. Retrying does not help."""

    public_message = "The AI service is unavailable right now. Please try again later."


class SarvamBadRequestError(SarvamError):
    """Other 4xx: the request itself is wrong (bad field, unknown model, too large)."""


class SarvamRateLimitedError(SarvamError):
    """429: too many requests. Retried with backoff."""

    retryable = True
    public_message = "The AI service is busy. Please try again in a moment."


class SarvamTransientError(SarvamError):
    """Timeouts, connection failures and 5xx responses. Retried with backoff."""

    retryable = True
    public_message = "The AI service is temporarily unavailable. Please try again."


class SarvamResponseError(SarvamError):
    """The call succeeded but the response is unusable (empty, truncated, filtered)."""
