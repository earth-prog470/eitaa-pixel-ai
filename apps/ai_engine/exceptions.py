class AIEngineError(Exception):
    """Base class for safe, actionable AI-engine failures."""

    code = "ai_engine_error"


class InvalidGenerationInput(AIEngineError):
    code = "invalid_input"


class ProviderConfigurationError(AIEngineError):
    code = "provider_configuration_error"


class ProviderNotConfigured(ProviderConfigurationError):
    code = "provider_not_configured"


class MissingProviderAPIKey(ProviderConfigurationError):
    code = "missing_provider_api_key"


class ProviderCapabilityUnavailable(AIEngineError):
    code = "provider_capability_unavailable"


class ProviderRequestError(AIEngineError):
    code = "provider_request_error"


class ProviderTimeoutError(AIEngineError):
    code = "provider_timeout"


class ProviderAuthenticationError(AIEngineError):
    code = "provider_authentication_error"


class ProviderRateLimitError(AIEngineError):
    code = "provider_rate_limit"


class ProviderAccountError(AIEngineError):
    code = "provider_account_error"


class ModelUnavailableError(AIEngineError):
    code = "model_unavailable"


class ProviderOutputError(AIEngineError):
    code = "provider_output_error"
