# Security and Privacy

## Reporting a vulnerability
Use GitHub's private vulnerability reporting (the repository's **Security** tab, then **Report a vulnerability**). Please do not open a public issue for a security problem.

## Family data stays private
`rodovid-studio` is built so that personal research never reaches the public branch:
- `main` contains only the engine, the templates, and documentation.
- `.gitignore` on `main` ignores every `cases/*` folder except `cases/_template/` and `cases/_template_uk/`.
- Real family work belongs on a local-only `personal/<slug>` branch. Never push that branch, and never fork this repository publicly with family data inside.
- Scans, PDFs, and generated sites are gitignored; store them in private cloud storage and verify them with the `SHA-256` values in `data/sources.json`.

If you accidentally pushed private data, treat it as published: rotate anything sensitive, remove it from history, and delete the remote repository if needed.
