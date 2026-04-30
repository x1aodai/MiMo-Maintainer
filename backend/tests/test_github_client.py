from app.services.github_client import parse_github_repo_url


def test_parse_https_url():
    assert parse_github_repo_url("https://github.com/openai/openai-python") == ("openai", "openai-python")


def test_parse_git_suffix():
    assert parse_github_repo_url("https://github.com/pallets/flask.git") == ("pallets", "flask")


def test_parse_ssh_url():
    assert parse_github_repo_url("git@github.com:fastapi/fastapi") == ("fastapi", "fastapi")
