import math
from datetime import datetime
from typing import Sequence

from textual.app import App, ComposeResult
from textual_plot import AxisFormatter, HiResMode, PlotWidget

from co_snow_reports import scrapers

HOUR = 3600
# candidate tick spacings, in seconds
STEPS = [HOUR, 3 * HOUR, 6 * HOUR, 12 * HOUR, 24 * HOUR, 48 * HOUR, 7 * 24 * HOUR]

RESORTS = {
    "winter_park": {
        "name": "Winter Park",
        "lat": 39.8916537,
        "lon": -105.7630624,
    },
    "copper": {
        "name": "Copper Mountain",
        "lat": 39.501419,
        "lon": -106.1516265,
    },
    "a_basin": {
        "name": "Arapahoe Basin",
        "lat": 39.637004,
        "lon": -105.872591,
    },
    "steamboat": {
        "name": "Steamboat",
        "lat": 40.454030,
        "lon": -106.757556,
    }
}


class DatetimeAxisFormatter(AxisFormatter):
    """X values are POSIX timestamps (seconds); labels are local datetimes."""

    def get_ticks(self, min_: float, max_: float, max_ticks: int = 8) -> list[float]:
        # smallest step that keeps the tick count within max_ticks
        span = max_ - min_
        self._step = next((s for s in STEPS if span / s <= max_ticks), STEPS[-1])
        # align ticks to whole steps from local midnight (12AM, 6AM, ...)
        local = datetime.fromtimestamp(min_)
        start = datetime(local.year, local.month, local.day).timestamp()
        start += math.ceil((min_ - start) / self._step) * self._step
        ticks = []
        t = start
        while t <= max_:
            ticks.append(t)
            t += self._step
        return ticks

    def get_labels_for_ticks(self, ticks: Sequence[float]) -> list[str]:
        fmt = "%a %-I%p" if getattr(self, "_step", HOUR) < 24 * HOUR else "%a %b %-d"
        return [datetime.fromtimestamp(t).strftime(fmt) for t in ticks]


class ForecastApp(App[None]):
    def __init__(self, ts) -> None:  # ts: your Timeseries
        super().__init__()
        self.ts = ts

    def compose(self) -> ComposeResult:
        yield PlotWidget()

    def on_mount(self) -> None:
        plot = self.query_one(PlotWidget)
        plot.set_x_formatter(DatetimeAxisFormatter())
        plot.plot(
            x=[dt.timestamp() for dt in self.ts.dts],
            y=self.ts.values,
            hires_mode=HiResMode.BRAILLE,
            label=self.ts.field,
        )
        plot.set_xlabel("Time")
        plot.set_ylabel(self.ts.field)

if __name__ == "__main__":
    resort = RESORTS["steamboat"]
    data = scrapers.scrape_caic_weather_forecast(datetime.now().date(), lat=resort["lat"], lon=resort["lon"])
    ForecastApp(data.timeseries["acc_snow"]).run()
