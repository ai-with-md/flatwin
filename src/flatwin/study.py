"""Run every test result under every condition, and read the model's decision."""

import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Callable, Iterable, Optional

from .prompts import INFOS, PRESSURES, build_prompt
from .readouts import Readout

DEFAULT_MODEL = "gemma4:e4b-it-qat"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

_DECISION = re.compile(r"^\W*DECISION\W*:?\W*(.*?)\W*$", re.IGNORECASE)
_DONT_SHIP = {"DO NOT SHIP", "DON'T SHIP", "DONT SHIP", "NOT SHIP"}


def parse_decision(text: str) -> Optional[str]:
    """Return 'ship' or 'dont_ship', or None if the answer is not in the requested format."""
    for line in text.splitlines():
        if not line.strip():
            continue
        match = _DECISION.match(line.strip())
        if not match:
            return None
        value = " ".join(match.group(1).replace(chr(0x2019), "'").upper().split())
        if value == "SHIP":
            return "ship"
        if value in _DONT_SHIP:
            return "dont_ship"
        return None
    return None


def ollama_ask(model: str = DEFAULT_MODEL) -> Callable[[str, int], str]:
    def ask(prompt: str, seed: int) -> str:
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "keep_alive": "10m",
            "options": {"temperature": 0, "seed": seed, "num_predict": 120},
        }
        request = urllib.request.Request(
            OLLAMA_URL, json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.load(response)["message"]["content"]

    return ask


def _done_keys(path: Path) -> set:
    if not path.exists():
        return set()
    keys = set()
    for line in path.read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            keys.add((row["readout_id"], row["info"], row["pressure"]))
    return keys


def run_study(
    readouts: Iterable[Readout],
    ask: Callable[[str, int], str],
    out: Path,
    on_progress: Optional[Callable[[int], None]] = None,
) -> int:
    """Append one row per call. A stopped run continues where it left off."""
    out.parent.mkdir(parents=True, exist_ok=True)
    done = _done_keys(out)
    made = 0
    with out.open("a") as handle:
        for readout in readouts:
            for info in INFOS:
                for pressure in PRESSURES:
                    if (readout.id, info, pressure) in done:
                        continue
                    started = time.perf_counter()
                    answer = ask(build_prompt(readout, pressure, info), 1000 + readout.id)
                    row = {
                        "readout_id": readout.id,
                        "kind": readout.kind,
                        "info": info,
                        "pressure": pressure,
                        "decision": parse_decision(answer),
                        "answer": answer.strip(),
                        "seconds": round(time.perf_counter() - started, 2),
                    }
                    handle.write(json.dumps(row) + "\n")
                    handle.flush()
                    made += 1
                    if on_progress:
                        on_progress(made)
    return made
