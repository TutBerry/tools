from tutberry.secrets import SecretValue, reveal_secret


def test_application_secret_is_masked_in_representations():
    marker = "synthetic-private-value"
    value = SecretValue(marker)
    for rendered in (str(value), repr(value), repr({"key": value}), f"{value}"):
        assert marker not in rendered
    assert reveal_secret(value) == marker
    assert reveal_secret("") == ""
