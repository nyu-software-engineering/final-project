"""Player preference management."""

MIN_SENSITIVITY = 0
MAX_SENSITIVITY = 100
DEFAULT_SENSITIVITY = 50
DEFAULT_INPUT_METHOD = "voice"


def get_default_settings() -> dict:
    """Return default preferences for newly registered players."""
    return {
        "microphone_sensitivity": DEFAULT_SENSITIVITY,
        "preferred_input_method": DEFAULT_INPUT_METHOD,
    }
