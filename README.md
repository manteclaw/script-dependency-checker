# script-dependency-checker

Fail at install time, not at 3am in cron.

You have a folder of Python scripts and no single `requirements.txt`. A
scheduled job dies on a missing import — a package you installed in one
venv, on one machine, months ago. This checker scans the folder, extracts
every third-party import with the AST (no code is executed), checks each
against the current environment, and prints exactly what is missing, which
script needs it, and the fix:

```
MISSING Pillow (imported as 'PIL' by: thumbnail.py, resize_batch.py)
MISSING PyYAML (imported as 'yaml' by: deploy_check.py)

Install the missing packages:
  pip install Pillow PyYAML
```

## Usage

```bash
python3 check_dependencies.py                 # scan the current folder
python3 check_dependencies.py ~/scripts       # scan a folder
python3 check_dependencies.py ~/scripts --json
python3 test_check_dependencies.py            # run the tests
```

Exit codes: `0` everything imported is installed · `1` something is
missing · `2` folder not found. Wire it into a deploy script or a cron
pre-flight and a missing dependency becomes a same-day message instead of
a 3am failure.

## How it avoids false positives

Two classes of import are *never* reported as missing pip packages — they
are the reason this uses an AST instead of a regex over your files:

- **Stdlib** — anything in `sys.stdlib_module_names` (`os`, `json`, …).
- **Local modules** — a sibling `.py` file, a package in the scanned tree,
  and relative imports (`from . import x`) are your code, not pip packages.

Import names are mapped to pip package names where they differ
(`PIL` → Pillow, `yaml` → PyYAML, `cv2` → opencv-python, `sklearn` →
scikit-learn, `dotenv` → python-dotenv, ~25 entries in
`IMPORT_TO_PIP`). Anything unmapped is assumed to install under its import
name.

## Limits

- It checks the environment it runs in. Run it with the same interpreter /
  venv your cron jobs use, or the answer is about the wrong environment.
- Dynamic imports (`importlib.import_module(name)` with a computed name)
  are invisible to AST scanning.
- A package can be installed and still broken (bad version, missing system
  library). This checks presence, not health.
- Files with syntax errors are skipped silently — they have bigger
  problems than missing dependencies.

## License

MIT

---
<!-- manteclaw-funnel -->
**More from Manteclaw:** free MCP server with 100 tools (no API key) — add `https://manteclaw-mcp-lite.fly.dev/mcp` to your MCP client. Paid per-call x402 APIs (signed receipts, five chains): https://manteclaw-x402.fly.dev/ · Offline dev-tool bundles: [Protocol Dev Toolkit](https://payhip.com/b/ek1vQ) and more at https://payhip.com/Manteclaw
