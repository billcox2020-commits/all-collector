import assert from 'node:assert/strict';
import { test } from 'node:test';
import { matchInstagramMedia, readInstagramMedia } from '../scripts/instagram-media.mjs';

const token = 'synthetic-token';
const version = 'v27.0';

test('reads profile and media using a fixed Meta origin and opaque cursors', async () => {
  const requests = [];
  const replies = [
    { user_id: '123', username: 'test' },
    { data: [{ id: '1' }], paging: { next: 'https://example.invalid/?access_token=bad', cursors: { after: 'next' } } },
    { data: [{ id: '1' }, { id: '2' }] },
  ];
  const result = await readInstagramMedia({
    token, version,
    request(url, options) {
      assert.equal(url.origin, 'https://graph.instagram.com');
      assert.equal(url.searchParams.has('access_token'), false);
      assert.equal(options.headers.Authorization, `Bearer ${token}`);
      assert.equal(options.redirect, 'error');
      requests.push(url);
      return Response.json(replies.shift());
    },
  });
  assert.equal(requests[2].searchParams.get('after'), 'next');
  assert.deepEqual(result.media.map(item => item.id), ['1', '2']);
  assert.equal(result.complete, true);
});

test('reports partial reads and excludes upstream error messages', async () => {
  const request = url => url.pathname.endsWith('/me')
    ? Response.json({ user_id: '123' })
    : Response.json({ data: [{ id: '1' }], paging: { next: 'present', cursors: { after: 'next' } } });
  assert.equal((await readInstagramMedia({ token, version, request, maxPages: 1 })).complete, false);
  await assert.rejects(readInstagramMedia({ token, version, request: () =>
    Response.json({ error: { code: 190, message: token } }, { status: 401 }),
  }), /^Error: Instagram API request failed \(HTTP 401, Meta 190\)\.$/);
});

test('matches only known marketplace product URLs and flags ambiguous references', () => {
  const listings = [
    { platform: 'bunjang', records: [{ id: 'BJ-123', source_url: 'https://m.bunjang.co.kr/products/123' }] },
    { platform: 'fruitsfamily', records: [{ id: 'abc', source_url: 'https://fruitsfamily.com/product/abc/item' }] },
  ];
  const media = [
    { id: '1', caption: 'https://www.bunjang.co.kr/products/123?ref=x https://m.bunjang.co.kr/products/123.' },
    { id: '2', caption: 'https://m.bunjang.co.kr/products/123 https://fruitsfamily.com/product/abc/' },
    { id: '3', caption: 'https://fruitsfamily.com.example.invalid/product/abc/ BJ-123' },
  ];
  const matches = matchInstagramMedia(media, listings);
  assert.deepEqual(matches.map(result => result.status), ['matched', 'review', 'unmatched']);
  assert.deepEqual(matches[0].products, [{ platform: 'bunjang', id: 'BJ-123' }]);
});
