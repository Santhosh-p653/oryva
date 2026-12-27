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
from .decisions_client import Decision, SarvamDecisionsClient
from .limiter import FAMILY_LIMITS, CallRateLimiter, family_limiter
from .question_generation import GenerationResult, GenerationStats, QuestionGenerator
from .stt_client import BatchTranscript, SarvamBatchSTTClient
from .translate_client import SarvamTranslateClient, Translation
from .tts_client import SarvamTTSClient, SpeechResult
from .usage import Pricing, UsageEvent, UsageLog, UsageRecord

__all__ = [
    "FAMILY_LIMITS",
    "BatchTranscript",
    "Decision",
    "SarvamBatchSTTClient",
    "SarvamDecisionsClient",
    "SarvamTTSClient",
    "SarvamTranslateClient",
    "SpeechResult",
    "Translation",
    "UsageEvent",
    "family_limiter",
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
