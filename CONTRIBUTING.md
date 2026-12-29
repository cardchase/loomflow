# Contributing to Loomflow

Thank you for helping to improve Loomflow. Bug reports, documentation, tests and new tools are all welcome.

## Before you start

- **Bugs:** search the [issues](https://github.com/cardchase/loomflow/issues) first. If the problem is new, open an issue with steps to reproduce it.
- **Larger changes:** open an issue before you write code, so that the approach can be agreed on.
- **Security problems:** follow the [security policy](SECURITY.md), and do not describe them in a public issue.

## Development setup

You need Python 3.11 or newer and Node.js 22 or newer.

```bash
git clone https://github.com/cardchase/loomflow.git
cd loomflow
./run.sh --dev      # Windows: .\run.ps1 -Dev
```

This starts Loomflow with live reloading at `http://localhost:5173`. The [architecture guide](docs/architecture.md) explains how the parts fit together.

| Folder | Contents |
| --- | --- |
| `backend/` | The engine, the tools and their tests |
| `frontend/` | The interface and its browser tests |
| `packaging/` | The installers |
| `docs/` | The documentation and the website |

## Add a tool

A new tool is one Python file, and its settings are made from its description. Follow [Building tools](docs/building-tools.md).

## Tests

Run the tests that cover your change before you open a pull request. After `run.sh` or `run.ps1` has run once, the Python environment is in `backend/venv`.

```bash
# Engine
cd backend
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -n 4
```

```bash
# Interface
cd frontend
npm run lint
npx playwright install chromium
npm run e2e
```

```bash
# Databases and cloud storage, against services in Docker
cd backend
docker compose -f tests/services.compose.yml up -d --wait
LOOMFLOW_TEST_SERVICES=1 pytest tests/test_connectors.py tests/test_database_safety.py
```

## Pull requests

1. Create a branch from `main` and keep the change to one topic.
2. Add or update tests.
3. Update the documentation when behaviour changes. If you changed a tool, run `python scripts/make_reference.py` in `backend/`.
4. Add a line to the [changelog](CHANGELOG.md) for anything a user would notice.
5. Explain what changed, why, and how you tested it.

GitHub checks the code, runs every test, including those against databases, and builds the packages for changes to the application. Those checks have to pass.

AI coding assistants are welcome. You are responsible for the result, so read, run and test it before you submit it. [RULES.md](RULES.md) has instructions you can give to an assistant.

## License

By contributing, you agree that your work is released under the [MIT License](LICENSE).
