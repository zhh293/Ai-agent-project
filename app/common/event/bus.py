import asyncio
from collections import defaultdict
from typing import AsyncIterator

from app.common.models import RuntimeEvent


class RuntimeEventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[RuntimeEvent]]] = defaultdict(set)

    async def publish(self, session_id: str, event: RuntimeEvent) -> None:
        queues = list(self._subscribers.get(session_id, set()))
        for queue in queues:
            await queue.put(event)

    def subscribe(self, session_id: str) -> asyncio.Queue[RuntimeEvent]:
        queue: asyncio.Queue[RuntimeEvent] = asyncio.Queue()
        self._subscribers[session_id].add(queue)
        return queue

    def unsubscribe(self, session_id: str, queue: asyncio.Queue[RuntimeEvent]) -> None:
        if session_id in self._subscribers:
            self._subscribers[session_id].discard(queue)
            if not self._subscribers[session_id]:
                del self._subscribers[session_id]

    async def listen(self, session_id: str) -> AsyncIterator[RuntimeEvent]:
        queue = self.subscribe(session_id)
        try:
            while True:
                yield await queue.get()
        finally:
            self.unsubscribe(session_id, queue)
