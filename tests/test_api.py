"""Mock BKW HTTP: explicit days, unpublished tomorrow and HTTPS redirects."""
from datetime import datetime, timedelta, timezone
import json
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import AsyncMock, MagicMock, patch
import aiohttp
from loader import load
api = load('api')
NOW = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)

class ApiTests(unittest.IsolatedAsyncioTestCase):
    def payload(self, offset=0, price=-0.05, empty=False, publication=None):
        start, _ = api.day_bounds(NOW, offset)
        return {'publication_timestamp': (publication or NOW).isoformat(), 'prices': [] if empty else [{
            'start_timestamp': start.isoformat(),
            'end_timestamp': (start+timedelta(minutes=15)).isoformat(),
            'feed_in': [{'unit': 'CHF_kWh', 'value': price}]}]}

    def response(self, status=200, payload=None, location=None):
        response = MagicMock()
        response.status = status
        response.headers = {} if location is None else {'Location': location}
        response.json = AsyncMock(return_value=payload)
        return response

    def client(self, *responses):
        session = MagicMock()
        contexts = []
        for response in responses:
            context = MagicMock()
            context.__aenter__ = AsyncMock(return_value=response)
            context.__aexit__ = AsyncMock(return_value=False)
            contexts.append(context)
        session.get.side_effect = contexts
        return api.BkwApi(session), session

    async def fetch(self, client, now=NOW):
        with patch.object(api, 'datetime') as clock:
            clock.now.return_value = now
            return await client.async_fetch()

    async def test_explicit_today_tomorrow_and_negative_price(self):
        c, s = self.client(self.response(payload=self.payload()), self.response(payload=self.payload(1, .2)))
        result = await self.fetch(c)
        self.assertEqual([x.price for x in result.slots], [-.05, .2])
        self.assertEqual(s.get.call_count, 2)
        for offset, call in enumerate(s.get.call_args_list):
            args, kwargs = call
            parsed = urlsplit(args[0]); params = parse_qs(parsed.query)
            self.assertEqual(parsed.scheme, 'https')
            self.assertEqual(parsed.hostname, 'api.bkw.ch')
            self.assertEqual(parsed.path, '/api/dyntariffs/v1/tariffs')
            start, end = api.day_bounds(NOW, offset)
            self.assertEqual(params, {'tariff_type':['feed_in'], 'start_timestamp':[start.isoformat()], 'end_timestamp':[end.isoformat()]})
            self.assertEqual(kwargs['timeout'].total, 30)
            self.assertFalse(kwargs['allow_redirects'])
            self.assertEqual(kwargs['headers']['Accept'], 'application/json')
        self.assertEqual(result.retrieved, NOW)

    async def test_unpublished_tomorrow_is_not_an_error(self):
        c, _ = self.client(self.response(payload=self.payload()), self.response(payload=self.payload(1, empty=True)))
        result = await self.fetch(c)
        self.assertEqual(len(result.slots), 1)

    async def test_empty_future_publication_does_not_poison_timestamp(self):
        c, _ = self.client(self.response(payload=self.payload()), self.response(payload=self.payload(1, empty=True, publication=NOW+timedelta(days=1))))
        self.assertEqual((await self.fetch(c)).publication, NOW)

    async def test_both_unpublished_raise(self):
        c, _ = self.client(self.response(payload=self.payload(empty=True)), self.response(payload=self.payload(1, empty=True)))
        with self.assertRaisesRegex(api.BkwApiError, 'No BKW feed-in tariffs'): await self.fetch(c)

    async def test_today_empty_tomorrow_valid(self):
        c, _ = self.client(self.response(payload=self.payload(empty=True)), self.response(payload=self.payload(1)))
        result = await self.fetch(c)
        self.assertEqual(result.slots[0].start, api.day_bounds(NOW, 1)[0])

    async def test_newest_nonempty_publication(self):
        tomorrow = NOW+timedelta(hours=1)
        c, _ = self.client(self.response(payload=self.payload()), self.response(payload=self.payload(1, publication=tomorrow)))
        self.assertEqual((await self.fetch(c)).publication, tomorrow)

    async def test_http_errors(self):
        for status in (400, 401, 403, 404, 429, 500):
            r=self.response(status=status); c, _ = self.client(r)
            with self.assertRaisesRegex(api.BkwApiError, f'HTTP {status}'): await self.fetch(c)
            r.json.assert_not_called()

    async def test_tomorrow_http_error_is_not_hidden(self):
        c, _ = self.client(self.response(payload=self.payload()), self.response(status=500))
        with self.assertRaisesRegex(api.BkwApiError, 'HTTP 500'): await self.fetch(c)

    async def test_invalid_json(self):
        r=self.response(); r.json.side_effect=json.JSONDecodeError('bad','',0)
        c,_=self.client(r)
        with self.assertRaises(api.BkwApiError): await self.fetch(c)

    async def test_invalid_empty_day_publication(self):
        c,_=self.client(self.response(payload={'publication_timestamp':'bad','prices':[]}))
        with self.assertRaises(api.BkwApiError): await self.fetch(c)

    async def test_invalid_prices(self):
        for value in (None, 'bad', float('nan')):
            p=self.payload(); p['prices'][0]['feed_in'][0]['value']=value
            c,_=self.client(self.response(payload=p))
            with self.assertRaises(api.BkwApiError): await self.fetch(c)

    async def test_timeout(self):
        c,s=self.client();s.get.side_effect=TimeoutError('timeout')
        with self.assertRaises(api.BkwApiError): await self.fetch(c)

    async def test_connection_error(self):
        c,s=self.client();s.get.side_effect=aiohttp.ClientConnectionError('offline')
        with self.assertRaises(api.BkwApiError): await self.fetch(c)

    async def test_same_host_redirects(self):
        for status in (301,302,303,307,308):
            r=self.response(status=status,location='/api/dyntariffs/v1/tariffs/')
            c,s=self.client(r,self.response(payload=self.payload()),self.response(payload=self.payload(1,empty=True)))
            self.assertEqual(len((await self.fetch(c)).slots),1)
            self.assertEqual(s.get.call_count,3)
            args,_=s.get.call_args_list[1]
            self.assertEqual(parse_qs(urlsplit(args[0]).query)['tariff_type'],['feed_in'])
            self.assertEqual(parse_qs(urlsplit(args[0]).query)['start_timestamp'],[api.day_bounds(NOW)[0].isoformat()])
            r.json.assert_not_called()

    async def test_refuses_unsafe_redirects(self):
        for target in ('http://api.bkw.ch/path','https://example.org/path','https://api.bkw.ch:8443/path','https://user:secret@api.bkw.ch/path','https://api.bkw.ch/path#fragment'):
            c,s=self.client(self.response(status=301,location=target))
            with self.assertRaisesRegex(api.BkwApiError,'unsafe redirect'): await self.fetch(c)
            self.assertEqual(s.get.call_count,1)

    async def test_redirect_without_location(self):
        c,_=self.client(self.response(status=301))
        with self.assertRaisesRegex(api.BkwApiError,'no Location'): await self.fetch(c)

    async def test_redirect_loop(self):
        c,_=self.client(self.response(status=301,location='/one'),self.response(status=301,location='/one'))
        with self.assertRaisesRegex(api.BkwApiError,'loop'): await self.fetch(c)

    async def test_redirect_limit(self):
        c,s=self.client(*(self.response(status=301,location=f'/hop{i}') for i in range(4)))
        with self.assertRaisesRegex(api.BkwApiError,'redirect limit'): await self.fetch(c)
        self.assertEqual(s.get.call_count,4)

    async def test_swiss_days_after_default_switch(self):
        late=NOW.replace(hour=20)
        c,s=self.client(self.response(payload=self.payload()),self.response(payload=self.payload(1,empty=True)))
        await self.fetch(c, late)
        first=parse_qs(urlsplit(s.get.call_args_list[0].args[0]).query)
        self.assertEqual(first['start_timestamp'],[api.day_bounds(late)[0].isoformat()])

    async def test_dst_day_bounds(self):
        for date, hours in ((datetime(2026,3,29,10,tzinfo=timezone.utc),23), (datetime(2026,10,25,10,tzinfo=timezone.utc),25)):
            start,end=api.day_bounds(date)
            payload=self.payload();payload['prices'][0]['start_timestamp']=start.isoformat();payload['prices'][0]['end_timestamp']=(start+timedelta(minutes=15)).isoformat()
            c,s=self.client(self.response(payload=payload),self.response(payload=self.payload(1,empty=True)))
            await self.fetch(c,date)
            params=parse_qs(urlsplit(s.get.call_args_list[0].args[0]).query)
            self.assertEqual(params['end_timestamp'],[end.isoformat()])
            self.assertEqual((end-start).total_seconds()/3600,hours)
