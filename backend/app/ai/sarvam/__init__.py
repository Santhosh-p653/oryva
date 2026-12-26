"""Public interface of the Sarvam layer. Only this package calls Sarvam."""

from .client import DEFAULT_MODEL, ChatResult, RetryPolicy, SarvamChatClient
from .dictate_client import DictateResult, SarvamDictateClient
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
from .question_generation import GenerationResult, GenerationStats, QuestionGenerator
from .usage import Pricing, UsageLog, UsageRecord

__all__ = [
    "DEFAULT_MODEL",
    "CallRateLimiter",
    "ChatResult",
    "DictateResult",
    "GenerationResult",
    "GenerationStats",
    "Pricing",
    "QuestionGenerator",
    "RetryPolicy",
    "SarvamAuthError",
    "SarvamBadRequestError",
    "SarvamChatClient",
    "SarvamDictateClient",
    "SarvamError",
    "SarvamInsufficientCreditsError",
    "SarvamRateLimitedError",
    "SarvamResponseError",
    "SarvamTransientError",
    "UsageLog",
    "UsageRecord",
]
