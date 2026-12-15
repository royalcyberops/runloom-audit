# Contributing

Start with a small reproducible issue. Use a temporary workspace and invented content. Please keep credentials, real session exports, personal paths and private URLs out of issues and commits.

Follow the source build in README, then run in the same environment.

```sh
python -m pip install pytest httpx playwright
python -m playwright install chromium
python -m pytest -q
npm --prefix web test
python tests/browser.py
```

Set CHROMIUM to a local Chromium executable if needed. After UI changes rebuild the web bundle and reinstall the wheel or use an editable installation. Run tests/measure.py on a quiet host to characterize idle overhead.

Use Python type hints for new interfaces and strict TypeScript. Format Python with Ruff and frontend files with Prettier. Include a safe near miss for every detection change. Prefer documented, opt-in interfaces. Explain what is observed and what is inferred. Keep the default path free of network services.

Maintainers should confirm all platform jobs, repeat the Windows quick start and inspect the artifact contents before tagging. Release instructions are in docs/LAUNCH.md.
