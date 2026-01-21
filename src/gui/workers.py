"""
Worker Thread Module
Background task execution for UI responsiveness

DrissionPage 使用同步 API，所以这里简化了异步处理逻辑
"""

import threading
import queue
from typing import Callable, Any, Optional
from dataclasses import dataclass
from enum import Enum


class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class TaskResult:
    """Result of a background task"""
    status: TaskStatus
    result: Any = None
    error: Optional[Exception] = None


class WorkerThread:
    """
    Background worker thread for executing tasks

    Keeps UI responsive by running long operations in background.
    Uses queue for thread-safe communication with main thread.

    现在使用同步 API，不再需要 asyncio
    """

    def __init__(self, root):
        """
        Initialize worker thread

        Args:
            root: Tkinter root widget for .after() scheduling
        """
        self.root = root
        self.result_queue: queue.Queue = queue.Queue()
        self.stop_event = threading.Event()
        self._current_thread: Optional[threading.Thread] = None
        self._is_running = False

    @property
    def is_running(self) -> bool:
        """Check if a task is currently running"""
        return self._is_running

    def start_task(
        self,
        task_func: Callable,
        callback: Callable[[TaskResult], None],
        *args,
        **kwargs
    ) -> None:
        """
        Start a background task

        Args:
            task_func: Function to execute (synchronous)
            callback: Function to call with result (runs on main thread)
            *args: Arguments for task_func
            **kwargs: Keyword arguments for task_func
        """
        if self._is_running:
            raise RuntimeError("A task is already running")

        self.stop_event.clear()
        self._is_running = True

        def worker():
            try:
                # Execute the synchronous function
                # Pass stop_event as first argument so task can check for cancellation
                result = task_func(self.stop_event, *args, **kwargs)

                if self.stop_event.is_set():
                    self.result_queue.put(TaskResult(
                        status=TaskStatus.CANCELLED
                    ))
                else:
                    self.result_queue.put(TaskResult(
                        status=TaskStatus.SUCCESS,
                        result=result
                    ))

            except Exception as e:
                self.result_queue.put(TaskResult(
                    status=TaskStatus.ERROR,
                    error=e
                ))

            finally:
                self._is_running = False

        # Start thread
        self._current_thread = threading.Thread(target=worker, daemon=True)
        self._current_thread.start()

        # Start polling for result
        self._poll_result(callback)

    def _poll_result(
        self,
        callback: Callable[[TaskResult], None],
        interval: int = 100
    ) -> None:
        """
        Poll result queue (runs on main thread)

        Args:
            callback: Callback function for result
            interval: Poll interval in milliseconds
        """
        try:
            result = self.result_queue.get_nowait()
            callback(result)
        except queue.Empty:
            # Continue polling if task is still running
            if self._is_running:
                self.root.after(interval, lambda: self._poll_result(callback, interval))

    def stop(self) -> None:
        """Request stop of current task"""
        self.stop_event.set()

    def wait(self, timeout: float = None) -> None:
        """
        Wait for current task to complete

        Args:
            timeout: Maximum wait time in seconds
        """
        if self._current_thread and self._current_thread.is_alive():
            self._current_thread.join(timeout)


class ProgressCallback:
    """
    Thread-safe progress callback

    Safely updates UI progress from background thread.
    """

    def __init__(self, root, update_func: Callable[[int, int], None]):
        """
        Initialize progress callback

        Args:
            root: Tkinter root widget
            update_func: Function to update progress (current, total)
        """
        self.root = root
        self.update_func = update_func
        self._lock = threading.Lock()

    def __call__(self, current: int, total: int) -> None:
        """
        Update progress (thread-safe)

        Args:
            current: Current progress value
            total: Total value
        """
        # Schedule update on main thread
        self.root.after(0, lambda: self.update_func(current, total))


class MessageCallback:
    """
    Thread-safe message callback

    Safely sends messages to UI from background thread.
    """

    def __init__(self, root, message_func: Callable[[str], None]):
        """
        Initialize message callback

        Args:
            root: Tkinter root widget
            message_func: Function to display message
        """
        self.root = root
        self.message_func = message_func

    def __call__(self, message: str) -> None:
        """
        Send message (thread-safe)

        Args:
            message: Message to display
        """
        self.root.after(0, lambda: self.message_func(message))


class MemberResultCallback:
    """
    Thread-safe member result callback

    Safely sends member operation results to UI from background thread.
    """

    def __init__(self, root, result_func: Callable):
        """
        Initialize member result callback

        Args:
            root: Tkinter root widget
            result_func: Function to handle member result
        """
        self.root = root
        self.result_func = result_func

    def __call__(self, member, result) -> None:
        """
        Send member result (thread-safe)

        Args:
            member: Member object
            result: OperationResult object
        """
        self.root.after(0, lambda: self.result_func(member, result))
