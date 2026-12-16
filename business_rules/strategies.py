from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class Period(str, Enum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


@dataclass(frozen=True)
class PeriodWindow:
    start: datetime
    end: datetime
    period: Period


class PeriodStrategy(ABC):
    @abstractmethod
    def get_window(self, now: datetime) -> PeriodWindow:
        raise NotImplementedError

    @abstractmethod
    def scale_calories(self, total: int) -> int:
        raise NotImplementedError


class DayStrategy(PeriodStrategy):
    def get_window(self, now: datetime) -> PeriodWindow:
        return PeriodWindow(
            start=now - timedelta(days=1), end=now, period=Period.DAY
        )

    def scale_calories(self, total: int) -> int:
        return total * 7


class WeekStrategy(PeriodStrategy):
    def get_window(self, now: datetime) -> PeriodWindow:
        return PeriodWindow(
            start=now - timedelta(days=7), end=now, period=Period.WEEK
        )

    def scale_calories(self, total: int) -> int:
        return total


class MonthStrategy(PeriodStrategy):
    def get_window(self, now: datetime) -> PeriodWindow:
        return PeriodWindow(
            start=now - timedelta(days=30), end=now, period=Period.MONTH
        )

    def scale_calories(self, total: int) -> int:
        return int(round(total * 7 / 30))


PERIOD_STRATEGIES = {
    Period.DAY: DayStrategy(),
    Period.WEEK: WeekStrategy(),
    Period.MONTH: MonthStrategy(),
}
