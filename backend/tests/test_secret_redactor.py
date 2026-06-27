from app.security.secret_redactor import SecretRedactor


def test_redacts_openai_and_github_tokens():
    text = "openai=sk-abcdefghijklmnopqrstuvwxyz github=ghp_abcdefghijklmnopqrstuvwxyz123456"

    redacted = SecretRedactor().redact(text)

    assert "sk-abcdefghijklmnopqrstuvwxyz" not in redacted
    assert "ghp_abcdefghijklmnopqrstuvwxyz123456" not in redacted
    assert "REDACTED" in redacted


def test_redacts_private_key_block():
    text = """-----BEGIN PRIVATE KEY-----
abc123
-----END PRIVATE KEY-----"""

    redacted = SecretRedactor().redact(text)

    assert "abc123" not in redacted
    assert "REDACTED" in redacted
