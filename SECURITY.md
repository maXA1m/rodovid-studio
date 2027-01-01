# Security and Privacy

## Reporting a vulnerability
Use GitHub's private vulnerability reporting (the repository's **Security** tab, then **Report a vulnerability**). Please do not open a public issue for a security problem.

## Family data stays private
`rodovid-studio` is built so that personal research never reaches the public branch:
- `main` contains only the engine, the empty starter templates, and documentation.
- `.gitignore` on `main` ignores every `cases/*` folder except `cases/_template/`, `cases/_template_uk/`, and `cases/_template_pl/`.
- Keep personal family work either in a standalone external workspace (`rodovid init --dir ~/my-family`) or on a local `personal/<slug>` branch. Never push personal branches to a public remote, and never fork this repository publicly with family data inside. If you created your own **private** template copy and want to back up `personal/*` there, opt that remote in explicitly with `git config rodovid.privateRemote origin`.
- Scans, raw DNA genotype exports, PDFs, and generated sites are gitignored; exported web JPEGs automatically strip EXIF/GPS metadata, and heavy originals stay in private cloud storage verified via `SHA-256` in `data/sources.json`.

If you accidentally pushed private data, treat it as published: rotate anything sensitive, remove it from history, and delete the remote repository if needed.
