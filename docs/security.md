# Security Notes

MiMo Maintainer runs untrusted code from arbitrary repositories. Treat every target repository as hostile.

Recommended production safeguards:

- Run workers on isolated machines or ephemeral runners.
- Use Docker with CPU, memory, process and timeout limits.
- Consider `SANDBOX_NETWORK=none` after dependencies are pre-installed.
- Mount only the target workspace; never mount host secrets into test containers.
- Keep `GITHUB_WRITE_ENABLED=false` until human review is in place.
- Use least-privilege GitHub tokens or GitHub Apps.
- Store secrets in a secret manager, not in `.env` committed to git.
- Redact tokens from logs.
- Add allowlists for repositories if exposed publicly.
- Add PR approval queues before pushing to upstream repositories.
