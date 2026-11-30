"""
Pixel Companion V2 - Event System
===================================
Lightweight publish / subscribe event bus used for decoupled communication
between engines (physics, animation, AI, UI).
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Callable, Dict, List

logger = logging.getLogger(__name__)


# ─── Event Name Constants ──────────────────────────────────────────────────────

PET_GRABBED: str = "pet.grabbed"
PET_RELEASED: str = "pet.released"
PET_THROWN: str = "pet.thrown"
PET_LANDED: str = "pet.landed"
PET_PETTED: str = "pet.petted"
PET_FED: str = "pet.fed"

MOOD_CHANGED: str = "mood.changed"
ANIMATION_CHANGED: str = "animation.changed"

SETTINGS_CHANGED: str = "settings.changed"
HABITAT_CHANGED: str = "habitat.changed"

PET_ADDED: str = "pet.added"
PET_REMOVED: str = "pet.removed"


# ─── EventBus ──────────────────────────────────────────────────────────────────

class EventBus:
    """Simple synchronous event bus.

    Usage::

        bus = EventBus()
        bus.subscribe("pet.grabbed", lambda pet_id, pos: print(pet_id, pos))
        bus.emit("pet.grabbed", pet_id="fluffy", pos=(100, 200))

    Callbacks are invoked in subscription order.  Exceptions inside a
    callback are logged but do **not** prevent other callbacks from firing.
    """

    def __init__(self) -> None:
        self._listeners: Dict[str, List[Callable[..., Any]]] = defaultdict(list)

    # ── Public API ─────────────────────────────────────────────────────────

    def subscribe(self, event_name: str, callback: Callable[..., Any]) -> None:
        """Register *callback* for *event_name*.

        The same callback can be registered multiple times; each registration
        is treated as a separate subscription.
        """
        self._listeners[event_name].append(callback)
        logger.debug("Subscribed %s to '%s'", callback, event_name)

    def unsubscribe(self, event_name: str, callback: Callable[..., Any]) -> bool:
        """Remove the first matching *callback* from *event_name*.

        Returns ``True`` if the callback was found and removed, ``False``
        otherwise.
        """
        listeners = self._listeners.get(event_name)
        if listeners is None:
            return False
        try:
            listeners.remove(callback)
            logger.debug("Unsubscribed %s from '%s'", callback, event_name)
            return True
        except ValueError:
            return False

    def emit(self, event_name: str, *args: Any, **kwargs: Any) -> None:
        """Invoke every callback registered for *event_name*.

        Positional and keyword arguments are forwarded directly to each
        callback.  If a callback raises, the exception is logged and
        remaining callbacks still execute.
        """
        listeners = self._listeners.get(event_name)
        if not listeners:
            return
        for callback in listeners[:]:  # shallow copy so mutations during iteration are safe
            try:
                callback(*args, **kwargs)
            except Exception:
                logger.exception(
                    "Error in event callback %s for '%s'",
                    callback,
                    event_name,
                )

    def clear(self, event_name: str | None = None) -> None:
        """Remove all listeners for *event_name*, or **all** listeners if
        *event_name* is ``None``."""
        if event_name is None:
            self._listeners.clear()
        else:
            self._listeners.pop(event_name, None)

    def listener_count(self, event_name: str) -> int:
        """Return the number of callbacks registered for *event_name*."""
        return len(self._listeners.get(event_name, []))

    # ── Dunder ─────────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        total = sum(len(v) for v in self._listeners.values())
        events = len(self._listeners)
        return f"<EventBus events={events} listeners={total}>"


# ─── Singleton ─────────────────────────────────────────────────────────────────

global_event_bus: EventBus = EventBus()
"""Application-wide event bus instance.  Import and use directly::

    from core.events import global_event_bus, PET_GRABBED
    global_event_bus.subscribe(PET_GRABBED, my_handler)
"""
