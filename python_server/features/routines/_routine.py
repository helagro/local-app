from typing import Any
from features.routines._api import get_routine_time
from log import log
from interfaces.api.server_app import get_routines
from collections.abc import Callable
import schedule

last_routine: str | None = None


def get_last_routine() -> str | None:
    return last_routine


class Routine:
    job: Any = None

    def __init__(self, name: str, time: str, function: Callable) -> None:
        self.name = name
        self.time = time
        self._function = function
        self.job = schedule.every().day.at(self.time).do(self._execute)

    def update(self) -> None:
        log(f"Skipped update for local routine {self.name}")

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r}, time={self.time!r})"

    def _execute(self) -> None:
        global last_routine

        log({"routine": "executing", "name": self.name})

        self._function()
        last_routine = self.name


class SyncedRoutine(Routine):

    def __init__(self, name: str, default_time: str, function: Callable) -> None:
        time = get_routine_time(name) or default_time
        super().__init__(name, time, function)

    def update(self) -> None:
        new_time = get_routine_time(self.name)
        if not new_time:
            log({"routine": "failed", "name": self.name, "reason": "could_not_be_fetched"})
            return

        if new_time != self.time:
            log({"routine": "updating", "name": self.name, "time_new": new_time})
            self.time = new_time
            schedule.cancel_job(self.job)
            self.job = schedule.every().day.at(self.time).do(self._function)
