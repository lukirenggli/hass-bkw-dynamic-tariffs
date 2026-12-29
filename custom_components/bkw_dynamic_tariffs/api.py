"""BKW feed-in client: explicit Swiss-day requests and safe HTTPS redirects."""
import json
from datetime import datetime, timezone
from urllib.parse import urlencode, urljoin, urlsplit

import aiohttp

from .const import API_URL, REQUEST_TIMEOUT
from .price import (
    InvalidTariffs, TariffData, day_bounds, parse_tariffs,
    parse_timestamp, slots_for_day,
)

REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
MAX_REDIRECTS = 3

class BkwApiError(Exception):
    """Unreachable API, unsafe redirect or invalid tariff data."""

class BkwApi:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self.session = session

    async def async_fetch(self) -> TariffData:
        """Fetch today and tomorrow separately; empty future days are normal.

        A combined multi-day request can return an empty list before tomorrow
        is published. Separate requests also bypass the API default-day switch.
        A failed HTTP request still fails the refresh so the coordinator can
        retain its valid cache and report the completed request as unsuccessful.
        """
        now = datetime.now(timezone.utc)
        days = []
        try:
            for offset in (0, 1):
                start, end = day_bounds(now, offset)
                data = await self._async_fetch_day(start, end, now)
                if data is not None:
                    days.append(data)
            if not days:
                raise BkwApiError("No BKW feed-in tariffs published for today or tomorrow")
            slots = tuple(sorted((slot for day in days for slot in day.slots),
                                 key=lambda slot: slot.start))
            return TariffData(slots, max(day.publication for day in days),
                              datetime.now(timezone.utc))
        except (aiohttp.ClientError, TimeoutError, json.JSONDecodeError,
                InvalidTariffs) as err:
            raise BkwApiError(str(err)) from err

    async def _async_fetch_day(self, start, end, retrieved):
        params = {"tariff_type": "feed_in",
                  "start_timestamp": start.isoformat(),
                  "end_timestamp": end.isoformat()}
        url = API_URL + "?" + urlencode(params)
        seen = {url}
        for hop in range(MAX_REDIRECTS + 1):
            async with self.session.get(
                url, headers={"Accept": "application/json"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                allow_redirects=False,
            ) as response:
                if response.status in REDIRECT_STATUSES:
                    if hop == MAX_REDIRECTS:
                        raise BkwApiError("BKW API exceeded the redirect limit")
                    location = response.headers.get("Location")
                    if not isinstance(location, str) or not location.strip():
                        raise BkwApiError("BKW API redirect has no Location header")
                    target = urljoin(url, location)
                    try:
                        parsed = urlsplit(target)
                        safe = (parsed.scheme == "https"
                                and parsed.hostname == urlsplit(API_URL).hostname
                                and parsed.port in (None, 443)
                                and parsed.username is None and parsed.password is None
                                and not parsed.fragment)
                    except ValueError:
                        safe = False
                    if not safe:
                        raise BkwApiError("BKW API refused an unsafe redirect")
                    # Preserve the explicit day on path-only canonical redirects.
                    if not parsed.query:
                        target += "?" + urlencode(params)
                    if target in seen:
                        raise BkwApiError("BKW API redirect loop detected")
                    seen.add(target)
                    url = target
                    continue
                if response.status != 200:
                    raise BkwApiError(f"BKW API returned HTTP {response.status}")
                payload = await response.json()
            # An unpublished day is explicitly represented as prices: [].
            # Validate its publication timestamp but do not let its timestamp
            # supersede the publication of the days that actually have prices.
            if isinstance(payload, dict) and payload.get("prices") == []:
                parse_timestamp(payload.get("publication_timestamp"))
                return None
            data = parse_tariffs(payload, retrieved)
            selected = slots_for_day(data.slots, start)
            if not selected:
                return None
            return TariffData(selected, data.publication, retrieved)
        raise BkwApiError("BKW API exceeded the redirect limit")
