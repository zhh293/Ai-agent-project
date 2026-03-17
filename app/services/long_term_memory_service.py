import re
from typing import Any

from app.common.models import Message


class LongTermMemoryService:
    def maybe_archive(self, session_payload: dict, max_messages: int, max_chars: int) -> None:
        messages = session_payload["messages"]
        memory = session_payload.setdefault("memory", {})
        archives = memory.setdefault("archives", [])
        archived_until = memory.get("archived_until", 0)
        keep_start = self._compute_keep_start(messages, max_messages, max_chars)
        if keep_start <= archived_until:
            return
        segment = messages[archived_until:keep_start]
        if segment:
            summary = self._summarize_segment(segment)
            keywords = self._keywords(summary)
            archives.append({"summary": summary, "keywords": keywords, "raw": segment})
        memory["archived_until"] = keep_start

    def retrieve(self, session_payload: dict, query: str, limit: int = 3) -> list[Message]:
        memory = session_payload.get("memory", {})
        archives = memory.get("archives", [])
        if not archives:
            return []
        query_keywords = set(self._keywords(query))
        scored: list[tuple[int, dict]] = []
        for item in archives:
            keywords = set(item.get("keywords", []))
            score = len(query_keywords & keywords)
            if score > 0:
                scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        results = []
        for _, item in scored[:limit]:
            results.append(Message(role="system", content=item["summary"]))
        return results

    def _compute_keep_start(self, messages: list[dict], max_messages: int, max_chars: int) -> int:
        keep_start = max(0, len(messages) - max_messages)
        total_chars = 0
        index = len(messages)
        for item in reversed(messages):
            content = item.get("content") or ""
            content_len = len(content)
            if total_chars + content_len > max_chars:
                break
            total_chars += content_len
            index -= 1
        keep_start = max(keep_start, index)
        return keep_start

    def _summarize_segment(self, segment: list[dict[str, Any]]) -> str:
        contents = [m.get("content") or "" for m in segment]
        if len(contents) <= 4:
            return " ".join(contents)
        head = " ".join(contents[:2])
        tail = " ".join(contents[-2:])
        return f"{head} ... {tail}"

    def _keywords(self, text: str) -> list[str]:
        tokens = re.findall(r"[\w\u4e00-\u9fff]+", text.lower())
        return [t for t in tokens if len(t) > 1]
