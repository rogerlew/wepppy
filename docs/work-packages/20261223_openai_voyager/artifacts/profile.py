"""Replay the anonymous GitHub profile count through December 23 of each year."""
from datetime import date
from html.parser import HTMLParser
import re
from urllib.request import urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dates, self.days = {}, {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "data-date" in fields and "id" in fields:
            self.dates[fields["id"]] = fields["data-date"]
        if tag == "tool-tip":
            self.current = self.dates.get(fields.get("for"))

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.current = None

    def handle_data(self, data):
        if self.current:
            match = re.match(r"(No|[\d,]+) contributions? on ", data.strip())
            if match:
                number = match[1].replace(",", "").replace("No", "0")
                self.days[self.current] = int(number)


def profile(year):
    url = f"https://github.com/users/rogerlew/contributions?from={year}-01-01&to={year}-12-31"
    with urlopen(url, timeout=25) as response:
        page = response.read().decode()
    cal = Calendar()
    cal.feed(page)
    days = {d: n for d, n in cal.days.items() if f"{year}-01-01" <= d <= f"{year}-12-23"}
    expected = (date(year, 12, 23) - date(year, 1, 1)).days + 1
    if len(days) != expected:
        raise ValueError(f"Check calendar markup for {year}: {len(days)} of {expected} days")
    quarters = [sum(v for d, v in days.items() if (int(d[5:7])-1)//3 == k)
                for k in range(4)]
    return [year, sum(days.values()), sum(v > 0 for v in days.values()), *quarters]


if __name__ == "__main__":
    print("year,through_dec23,active_dates,q1,q2,q3,q4_through_dec23")
    for yr in range(2014, 2027):
        print(*profile(yr), sep=",", flush=True)
