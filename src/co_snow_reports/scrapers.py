import math
import re
from dataclasses import dataclass
from datetime import date, datetime

import requests
import chompjs


@dataclass(slots=True, frozen=True)
class Point:
    """A timeseries data point"""
    dt: datetime
    value: float

@dataclass(slots=True, frozen=True)
class Timeseries:
    field: str
    points: list[Point]

    @property
    def dts(self):
        return [point.dt for point in self.points]

    @property
    def values(self):
        return [point.value for point in self.points]

@dataclass(frozen=True)
class Dataset:
    date: date
    timeseries: dict[str, Timeseries]

    @property
    def fields(self):
        return set(self.timeseries.keys())


def scrape_caic_weather_forecast(
    date: date,
    lat: float,
    lon: float,
    res: int = 4,
    regex=re.compile(r"\bseries:\s*\["),
) -> Dataset:
    date = date.strftime("%Y-%m-%d")

    url = f"https://looper.avalanche.state.co.us/iptfcst/ptfcst.php?idate={date}&res={res}&lat={lat}&lon={lon}"

    res = requests.get(url)
    if (status := res.status_code) != 200:
        print(f"Got unexpected http status {status} from {url}:\n{res.text}")
        return

    # parse html response and extract the embedded weather forecast data
    html = res.text
    # Parse only the `series: [...]` array. The full chart config contains
    # JS that chompjs can't handle (e.g. `labelFormatter: function() {...}`).
    # chompjs stops at the array's matching `]`, so passing the rest of the
    # page is fine.
    m = regex.search(html)
    if m is None:
        raise ValueError(f"no Highcharts series config found in {url}")
    raw_js_obj = html[m.end() - 1 :]
    # chompjs parses literals, not expressions: evaluate products like
    # `pointInterval: 3600 * 1000` before parsing.
    raw_js_obj = re.sub(
        r"\b\d+(?:\s*\*\s*\d+)+\b",
        lambda m: str(math.prod(int(n) for n in m[0].split("*"))),
        raw_js_obj,
    )
    data = chompjs.parse_js_object(raw_js_obj)

    # convert raw data to more structured format
    timeseries = {}
    for row in data:
        try:
            field_name = row["name"].lower().replace(" ", "_")
        except KeyError as e:
            print("Could not find 'name' field in row")
            print(row)

        points = []
        if len(row["data"][0]) == 2:
            for raw_time, raw_value in row["data"]:
                points.append(Point(
                    dt=datetime.fromtimestamp(raw_time / 1000),
                    value=raw_value,
                ))
            timeseries[field_name] = Timeseries(
                field=field_name,
                points=points,
            )
        else:
            print(f"Unexpected data shape for row: {row['name']}")
            print(row)

    return Dataset(date=date, timeseries=timeseries)


if __name__ == "__main__":
    # winter park CO
    winter_park = scrape_caic_weather_forecast(
        datetime.now().date(),
        lat=39.8916537,
        lon=-105.7630624,        
    )
    print("Winter Park")
    print(winter_park)
    print(winter_park.fields)

    copper = scrape_caic_weather_forecast(
        datetime.now().date(),
        lat=39.501419,
        lon=-106.1516265,
    )
    print("Copper Mountain")
    print(copper)
    print(copper.fields)

    a_basin = scrape_caic_weather_forecast(
        datetime.now().date(),
        lat=39.637004,
        lon=-105.872591,
    )
    print("Arapahoe Basin")
    print(a_basin)
    print(a_basin.fields)
