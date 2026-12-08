"""Redacted representation for application-owned credentials."""


class SecretValue:
    def __init__(self, value: str):
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "SecretValue('**********')"

    __str__ = __repr__


def reveal_secret(value: SecretValue | str) -> str:
    """Accept string overrides in Django tests; unwrap only at use sites."""
    return value.reveal() if isinstance(value, SecretValue) else value
