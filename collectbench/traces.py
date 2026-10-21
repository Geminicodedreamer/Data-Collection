from __future__ import annotations
import json
import os
from pathlib import Path
from .utils import canonical, digest

class EventLog:
    """Hash chained, append-only journal, with deterministic replay after a crash."""
    def __init__(self, path, resume=False):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events = self.read(self.path) if self.path.exists() else []
        if self.events and not resume:
            raise FileExistsError(f"Refusing to overwrite {self.path}")
        self.cursor = 0
    @staticmethod
    def read(path):
        result, parent = [], "0" * 64
        with Path(path).open("rb") as f:
            lines = f.readlines()
        for line in lines:
            try:
                event = json.loads(line)
            except (ValueError, UnicodeDecodeError) as exc:
                raise ValueError("Incomplete journal: preserve and repair the final transaction explicitly") from exc
            expected = event.pop("event_hash")
            if event["parent_hash"] != parent or digest(event) != expected or event["sequence"] != len(result):
                raise ValueError("Journal hash chain conflict")
            event["event_hash"] = expected
            result.append(event)
            parent = expected
        return result
    def append(self, kind, payload):
        event = dict(sequence=self.cursor, parent_hash=self.events[self.cursor-1]["event_hash"] if self.cursor else "0"*64,
                     kind=kind, payload=payload)
        event["event_hash"] = digest(event)
        if self.cursor < len(self.events):
            if canonical(self.events[self.cursor]) != canonical(event):
                raise ValueError(f"Replay diverged at journal event {self.cursor}")
        else:
            with self.path.open("ab") as f:
                f.write(canonical(event) + b"\n")
                f.flush()
                os.fsync(f.fileno())
            self.events.append(event)
        self.cursor += 1
        return event
    def finish_replay(self):
        if self.cursor != len(self.events):
            raise ValueError("Unconsumed journal events; execution does not match the saved run")
