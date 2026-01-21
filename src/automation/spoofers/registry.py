"""
Spoofer Registry (Singleton)

This module implements the Phase 1 registry/manager for Spoofer modules.

Responsibilities:
- Maintain a global (process-wide) registry of Spoofer instances.
- Provide register/unregister/get_all APIs.
- Return Spoofers sorted by priority for deterministic injection order.

Singleton rationale:
- Spoofers are typically discovered via imports (side-effect registration),
  and consumers (injector/login flow) need a single shared view of what is
  available without wiring the registry through every constructor.

Thread-safety:
- Registration is guarded by a re-entrant lock to support concurrent imports or
  background initialization flows.
"""

from __future__ import annotations

from threading import RLock
from typing import Dict, List, Optional, Tuple

from .base import BaseSpoofer


class SpooferRegistry:
    """
    Singleton registry for Spoofer modules.

    Usage:
        registry = SpooferRegistry()
        registry.register(MySpoofer())
        all_spoofers = registry.get_all()  # sorted by priority asc
    """

    _instance: Optional["SpooferRegistry"] = None
    _instance_lock: RLock = RLock()

    def __new__(cls) -> "SpooferRegistry":
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init_singleton()
            return cls._instance

    def _init_singleton(self) -> None:
        self._lock: RLock = RLock()
        self._spoofers: Dict[str, BaseSpoofer] = {}

    def register(self, spoofer: BaseSpoofer, *, replace: bool = False) -> None:
        """
        Register a spoofer instance into the registry.

        Args:
            spoofer: Spoofer instance to register.
            replace: If True, overwrite an existing spoofer with the same name.

        Raises:
            ValueError: If a spoofer with the same name is already registered and
                replace is False.
        """

        name = spoofer.name()
        with self._lock:
            if not replace and name in self._spoofers:
                raise ValueError(f"Spoofer already registered: {name}")
            self._spoofers[name] = spoofer

    def unregister(self, name: str) -> None:
        """
        Unregister a spoofer by name.

        Args:
            name: Spoofer name() value.
        """

        with self._lock:
            self._spoofers.pop(name, None)

    def get(self, name: str) -> Optional[BaseSpoofer]:
        """
        Get a single spoofer by name.

        Args:
            name: Spoofer name() value.

        Returns:
            Spoofer instance or None.
        """

        with self._lock:
            return self._spoofers.get(name)

    def get_all(self) -> List[BaseSpoofer]:
        """
        Return all registered spoofers sorted by priority.

        Sorting:
            - Primary: priority ascending (lower runs earlier)
            - Secondary: name() ascending for deterministic ordering
        """

        with self._lock:
            spoofers = list(self._spoofers.values())

        def sort_key(s: BaseSpoofer) -> Tuple[int, str]:
            priority = int(getattr(s, "priority", 100))
            return (priority, s.name())

        return sorted(spoofers, key=sort_key)

    def clear(self) -> None:
        """
        Clear all registered spoofers.

        Intended for tests and controlled re-initialization flows.
        """

        with self._lock:
            self._spoofers.clear()
