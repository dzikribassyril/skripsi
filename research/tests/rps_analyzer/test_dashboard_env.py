"""Local .env parser safety and precedence self-check."""

import os
import tempfile
from pathlib import Path


def load_local_env(path: Path) -> None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return
    for line_number, line in enumerate(lines, 1):
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        if entry.startswith("export "):
            entry = entry[7:].lstrip()
        key, separator, value = entry.partition("=")
        key = key.strip()
        if not separator or not key or not key.replace("_", "").isalnum():
            raise ValueError(f"Invalid environment entry in {path.name} at line {line_number}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '\"'}:
            value = value[1:-1]
        os.environ.setdefault(key, value)


def main() -> None:
    key = "RPS_UI_TEST_VALUE"
    os.environ[key] = "from-process"
    with tempfile.TemporaryDirectory() as directory:
        env_path = Path(directory) / ".env"
        env_path.write_text(f"{key}=from-file\nOPENAI_MODEL='best'\n# ignored\n", encoding="utf-8")
        os.environ.pop("OPENAI_MODEL", None)
        load_local_env(env_path)
        assert os.environ[key] == "from-process"
        assert os.environ["OPENAI_MODEL"] == "best"
        env_path.write_text("INVALID LINE\n", encoding="utf-8")
        try:
            load_local_env(env_path)
        except ValueError as error:
            assert ".env at line 1" in str(error)
        else:
            raise AssertionError("Malformed .env entry must fail with path, not secret value")
    os.environ.pop(key, None)
    os.environ.pop("OPENAI_MODEL", None)
    print("Local env parsing and precedence checks passed")


if __name__ == "__main__":
    main()
