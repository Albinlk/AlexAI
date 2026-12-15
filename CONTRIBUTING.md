# Contributing

Thanks for your interest in improving Jarvis + Workshop.

## Run it locally

1. Python 3.10+ and Google Chrome. No `pip install` or npm step: the server uses only the standard library.
2. `cp .env.example .env` (or create `config.json`, see the README) and set your own model endpoint and key.
3. `python build.py` to index `notes/`, then `python server.py`.
4. Open <http://127.0.0.1:4700/index.html>.

## Tests

Offline checks (these run in CI and need no API key):

```
python -m unittest discover -s tests -p "test_*.py"
python drill.py
python build.py
```

`preflight.py` and `tests/live_workshop_check.py` call a real model endpoint; run them when you change model
calls or prompts.

## Pull requests

1. Fork the repository and create a branch from `master`.
2. Keep changes focused; add or update tests in `tests/` for behaviour changes.
3. Make sure the offline checks pass.
4. Never commit `.env`, `config.json`, API keys, `builds/`, or personal notes. Sample notes in `notes/` must stay
   fictional.
5. Open a pull request and fill in the template.

By contributing you agree that your contributions are licensed under the MIT License of this project.
Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).
