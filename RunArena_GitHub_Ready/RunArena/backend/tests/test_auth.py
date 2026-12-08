from app.auth import hash_password, verify_password


def test_password_hash_is_salted_and_verifiable():
    first = hash_password("a-strong-password-123")
    second = hash_password("a-strong-password-123")
    assert first != second
    assert verify_password("a-strong-password-123", first)
    assert not verify_password("not-the-password", first)


def test_password_verifier_rejects_malformed_hash():
    assert not verify_password("anything", "not-a-valid-hash")
