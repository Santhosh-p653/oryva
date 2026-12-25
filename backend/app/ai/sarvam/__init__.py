"""Public interface of the Sarvam layer. Only this package calls Sarvam."""

from .client import DEFAULT_MODEL, ChatResult, RetryPolicy, SarvamChatClient
from .errors import (
    SarvamAuthError,
    SarvamBadRequestError,
    SarvamError,
    SarvamInsufficientCreditsError,
    SarvamRateLimitedError,
    SarvamResponseError,
    SarvamTransientError,
)
from .limiter import CallRateLimiter
from .usage import Pricing, UsageLog, UsageRecord

__all__ = [
    "DEFAULT_MODEL",
    "CallRateLimiter",
    "ChatResult",
    "Pricing",
    "RetryPolicy",
    "SarvamAuthError",
    "SarvamBadRequestError",
    "SarvamChatClient",
    "SarvamError",
    "SarvamInsufficientCreditsError",
    "SarvamRateLimitedError",
    "SarvamResponseError",
    "SarvamTransientError",
    "UsageLog",
    "UsageRecord",
]
