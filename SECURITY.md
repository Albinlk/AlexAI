# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Report privately through GitHub Security Advisories: open the repository's **Security** tab and click
**Report a vulnerability**. Include the affected version or commit, steps to reproduce, and the impact you
expect. You will get a reply as soon as the maintainer can look at it; please allow time for a fix before any
public disclosure.

## Scope

Of particular interest:

- Escapes from the sandboxed stage (`viewer/stage.html`, `sandbox="allow-scripts"`, `connect-src 'none'`).
- Ways to read `config.json`, `.env`, or files outside `viewer/` through the server.
- Authentication bypass when `JARVIS_ACCESS_TOKEN` is set, or cross-origin requests to POST endpoints.
- Server-side request forgery through image URLs returned by a provider.

## Supported versions

Only the latest commit on `master` is supported.

## Your own deployment

The server listens on `127.0.0.1` by default. If you expose it, set a long random `JARVIS_ACCESS_TOKEN`, put it
behind HTTPS, and keep your API keys in environment variables, never in the repository.
