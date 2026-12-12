"""Read the authored topic map and pack that travel with every distribution."""

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("data")


@lru_cache(maxsize=None)
def load(name):
    if name not in {"topics", "p1", "sources"}:
        raise ValueError("Unknown catalogue.")
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def normalize(text):
    return " ".join(text.casefold().replace("-", " ").split())


def topic_for(text):
    query = normalize(text)
    for topic in load("topics"):
        if query in {normalize(word) for word in [topic["id"], topic["title"], *topic["aliases"]]}:
            return topic
    return None
