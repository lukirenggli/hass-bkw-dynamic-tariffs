# BKW Dynamic Tariffs 1.1.2

## Fixes

- Migrate to BKW's current `/api/dyntariffs/v1/tariffs` endpoint, fixing setup failures caused by HTTP 301 on the legacy endpoint.
- Request today's and tomorrow's feed-in tariffs separately, using explicit `Europe/Zurich` calendar-day boundaries. This avoids the API's default-day switch and empty combined multi-day responses.
- Treat an unpublished day (`prices: []`) as missing data rather than a setup failure when the other day has valid tariffs. Missing future tariffs are never estimated or replaced with zero.
- Handle bounded redirects only within the BKW API HTTPS host. HTTP downgrades, other hosts, credentials in redirect URLs, redirect loops and excessive redirects are rejected.
- Exclude the large `prices`, `forecast` and `slots` attributes from Recorder storage. They remain available live for dashboards and automations; scalar sensor history is retained according to your Recorder configuration.

## Optional examples

- Add a complete Sections dashboard with ApexCharts: 12 hours of history and 12 hours ahead, negative prices and a zero line.
- Add an automation blueprint for notifications when the current feed-in remuneration becomes negative. The default action creates a Home Assistant notification; users can choose their own notification actions.
- Dashboard and blueprint examples are optional and must be imported separately. Installing the integration does not create dashboards or automations automatically.

## Updating

- Requires Home Assistant 2026.11.0 or newer.
- Update through Marketplace, then restart Home Assistant to load the new Python code.
- No reconfiguration is required. Existing entity unique IDs, thresholds and optional-entity activation choices are preserved.
- If manually copying files over an old installation, remove any leftover `custom_components/bkw_dynamic_tariffs/brand/icon.svg`; the SVG source belongs in `assets/icon.svg`. Keep the PNG icons.

## Important limitations

- Automatic refresh remains every 12 hours. Each normal refresh performs two HTTP requests: one for today and one for tomorrow. Startup, setup and manual refresh cause additional refreshes; redirects can add requests.
- Tomorrow's tariffs are only available after BKW publishes them. A 12-hour polling schedule cannot guarantee 12 hours of uninterrupted future coverage. Use the refresh button if newly published tariffs are needed sooner.
- HTTP failures or invalid responses still fail the refresh; the integration retains already loaded, still-valid cached tariffs. No cache is persisted across restarts.
- Large tariff-list attributes are no longer stored for historical reconstruction. Charts using live forecast attributes continue to work.
- Prices are BKW feed-in remuneration in CHF/kWh, not electricity consumption rates, and can be negative.

Independent community project; not an official BKW or Home Assistant integration. MIT license applies to the project code, not to BKW tariff data or third-party trademarks.
