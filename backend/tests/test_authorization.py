from app.security.authorization import AuthorizationGate


def test_authorized_repo_passes():
    gate = AuthorizationGate(authorized_repos="x1aodai/MiMo-Maintainer", require_authorized_repo=True)

    decision = gate.is_authorized("x1aodai", "MiMo-Maintainer")

    assert decision.allowed is True


def test_unauthorized_repo_is_blocked():
    gate = AuthorizationGate(authorized_repos="x1aodai/MiMo-Maintainer", require_authorized_repo=True)

    decision = gate.is_authorized("other", "repo")

    assert decision.allowed is False
    assert "not authorized" in decision.reason


def test_wildcard_is_disabled_by_default():
    gate = AuthorizationGate(authorized_repos="x1aodai/*", require_authorized_repo=True)

    decision = gate.is_authorized("x1aodai", "another-repo")

    assert decision.allowed is False
    assert "disabled by default" in decision.reason
