# -*- coding: utf-8 -*-
"""Session model: one recorded step, and the session that owns them."""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Step:
    """One thing the user did, already rewritten into human language."""

    time: str
    kind: str          # 处理 / 数据 / 视图 / 标记
    text: str
    state: str = "OK"  # OK / 错误 / 提示
    raw: dict = field(default_factory=dict)
    snapshot: str = ""  # base64 JPEG of the canvas at that moment (may be empty)

    def to_dict(self, with_snapshot=False):
        data = {"time": self.time, "kind": self.kind, "text": self.text,
                "state": self.state, "raw": self.raw}
        if with_snapshot and self.snapshot:
            data["snapshot"] = self.snapshot
        return data


class Session:
    """A single recording. Holds steps and writes them to JSON."""

    def __init__(self):
        self.started_at = None
        self.ended_at = None
        self.title = ""
        self.steps = []
        self.meta = {}

    def start(self):
        self.started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.ended_at = None
        self.steps = []

    def finish(self):
        if self.ended_at is None:
            self.ended_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def resume(self):
        """Reopen a finished session so recording can continue where it stopped.

        ``ended_at`` is cleared because the session is live again; keeping it
        would make the handout report a duration that stops at the last stop.
        """
        if not self.started_at:
            self.started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.ended_at = None
        return self

    def add(self, step):
        self.steps.append(step)
        return step

    def __len__(self):
        return len(self.steps)

    # ------------------------------------------------------------------ stats
    def summary(self):
        """Counts used by the handout overview card."""
        kinds = {}
        algorithms = []
        for step in self.steps:
            kinds[step.kind] = kinds.get(step.kind, 0) + 1
            alg = (step.raw or {}).get("algorithm_title")
            if alg and alg not in algorithms:
                algorithms.append(alg)
        return {
            "total": len(self.steps),
            "kinds": kinds,
            "algorithms": algorithms,
            "errors": sum(1 for s in self.steps if s.state == "错误"),
            "snapshots": sum(1 for s in self.steps if s.snapshot),
        }

    # --------------------------------------------------------------- persist
    def to_dict(self, with_snapshot=False):
        return {
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "title": self.title,
            "meta": self.meta,
            "steps": [s.to_dict(with_snapshot) for s in self.steps],
        }

    def save(self, path, with_snapshot=False):
        folder = os.path.dirname(path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(with_snapshot), f, ensure_ascii=False, indent=2)
        return path
