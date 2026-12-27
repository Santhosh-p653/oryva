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
from .doc_ai_client import ParsedDocument, SarvamDocAIClient
from .dubbing_client import DUBBING_TARGET_CODES, DubbingExport, DubbingJob, SarvamDubbingClient
from .limiter import FAMILY_LIMITS, CallRateLimiter, family_limiter
from .question_generation import GenerationResult, GenerationStats, QuestionGenerator
from .samvaad_client import SamvaadClient, SamvaadSession
from .stt_client import BatchTranscript, SarvamBatchSTTClient
from .translate_client import SarvamTranslateClient, Translation
from .transliterate_client import SarvamTransliterateClient, Transliteration
from .tts_client import SarvamTTSClient, SpeechResult
from .usage import Pricing, UsageEvent, UsageLog, UsageRecord

__all__ = [
    "FAMILY_LIMITS",
    "BatchTranscript",
    "DUBBING_TARGET_CODES",
    "Decision",
    "DubbingExport",
    "DubbingJob",
    "ParsedDocument",
    "SamvaadClient",
    "SamvaadSession",
    "SarvamBatchSTTClient",
    "SarvamDecisionsClient",
    "SarvamDocAIClient",
    "SarvamDubbingClient",
    "SarvamTTSClient",
    "SarvamTranslateClient",
    "SarvamTransliterateClient",
    "SpeechResult",
    "Translation",
    "Transliteration",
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
