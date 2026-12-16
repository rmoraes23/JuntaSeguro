"""Histórico de operações e preferências, gravados na pasta do usuário."""

import datetime
import json
import logging

from .theme import data_dir

HISTORY_FILE = data_dir() / "historico.jsonl"
SETTINGS_FILE = data_dir() / "preferencias.json"
LOG_FILE = data_dir() / "juntaseguro.log"

logging.basicConfig(
    filename=str(LOG_FILE), filemode="a", encoding="utf-8",
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S", level=logging.INFO,
)
logger = logging.getLogger("JuntaSeguro")


def add_history(tool: str, source: str, ok: bool, detail: str = "") -> dict:
    entry = {
        "when": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tool": tool, "source": source, "ok": ok, "detail": detail,
    }
    try:
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError as e:
        logger.error("Não foi possível gravar o histórico: %s", e)
    (logger.info if ok else logger.error)("%s | %s | %s", tool, source, detail)
    return entry


def load_history(limit: int = 500) -> list[dict]:
    if not HISTORY_FILE.exists():
        return []
    entries = []
    with open(HISTORY_FILE, encoding="utf-8") as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries[-limit:]


def clear_history() -> None:
    HISTORY_FILE.write_text("", encoding="utf-8")


def load_settings() -> dict:
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_settings(**values) -> None:
    data = load_settings()
    data.update(values)
    try:
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
