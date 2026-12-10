"""Bounded, worker-owned snapshots for source-order editor execution."""

from __future__ import annotations

import pickle
import sys
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from lemma_math import Session

from .analysis import MAX_LINES, MAX_SOURCE_BYTES
from .execution import execute_line


@dataclass(frozen=True, slots=True)
class _LineSnapshot:
    key: bytes
    source: str
    environment: bytes
    result: bytes

    @property
    def size(self) -> int:
        return 64 + sum(
            sys.getsizeof(value)
            for value in (self, self.key, self.source, self.environment, self.result)
        )


class SnapshotCache:
    """Cache immutable serialized environment snapshots with per-document LRU eviction."""

    def __init__(
        self, max_bytes: int = 16 * 1024 * 1024, max_documents: int = 8
    ) -> None:
        if max_bytes < 0 or max_documents < 1:
            raise ValueError("Invalid snapshot cache limits.")
        self.max_bytes = max_bytes
        self.max_documents = max_documents
        self._documents: OrderedDict[str, tuple[_LineSnapshot, ...]] = OrderedDict()
        self.retained_bytes = 0

    def run(
        self,
        document: str,
        source: str,
        progress: Callable[[int, dict[str, Any] | None], None] | None = None,
        line_start: Callable[[int], None] | None = None,
    ) -> dict[str, Any]:
        """Return a fresh-equivalent execution, reusing the unchanged source prefix."""
        try:
            encoded = source.encode("utf-8")
        except UnicodeError as error:
            raise ValueError("Source is not valid UTF-8 text.") from error
        lines = source.split("\n")
        if len(encoded) > MAX_SOURCE_BYTES or len(lines) > MAX_LINES:
            raise ValueError("Source snapshot exceeds the execution limit.")
        previous = self._documents.pop(document, ())
        if previous:
            self.retained_bytes -= (
                512 + sys.getsizeof(document) + sum(item.size for item in previous)
            )
        session = Session()
        snapshots: list[_LineSnapshot] = []
        results: list[dict[str, Any]] = []
        key = bytes(32)
        matched = True
        cacheable = True
        size = 512 + sys.getsizeof(document)
        for index, text in enumerate(lines):
            if line_start is not None:
                line_start(index + 1)
            key = sha256(key + text.encode("utf-8")).digest()
            if (
                matched
                and index < len(previous)
                and previous[index].key == key
                and previous[index].source == text
            ):
                item = previous[index]
                snapshots.append(item)
                size += item.size
                result = pickle.loads(item.result)
                if result is not None:
                    results.append(result)
                if progress is not None:
                    progress(index + 1, result)
                continue
            if matched:
                matched = False
                if snapshots:
                    session._environment = pickle.loads(snapshots[-1].environment)
            result = execute_line(session, index + 1, text)
            if result is not None:
                results.append(result)
            if progress is not None:
                progress(index + 1, result)
            if not cacheable:
                continue
            try:
                environment = pickle.dumps(session._environment, protocol=5)
                presentation = pickle.dumps(result, protocol=5)
            except (pickle.PickleError, TypeError, AttributeError, RecursionError):
                snapshots = []
                cacheable = False
                continue
            item = _LineSnapshot(key, text, environment, presentation)
            size += item.size
            if size > self.max_bytes:
                snapshots = []
                cacheable = False
                continue
            snapshots.append(item)
        if snapshots and len(snapshots) == len(lines):
            size = 512 + sys.getsizeof(document) + sum(item.size for item in snapshots)
            while self._documents and (
                len(self._documents) >= self.max_documents
                or self.retained_bytes + size > self.max_bytes
            ):
                evicted_document, evicted = self._documents.popitem(last=False)
                self.retained_bytes -= (
                    512
                    + sys.getsizeof(evicted_document)
                    + sum(item.size for item in evicted)
                )
            self._documents[document] = tuple(snapshots)
            self.retained_bytes += size
        return {"revision": sha256(encoded).hexdigest(), "lines": results}
