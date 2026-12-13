const origin = 'https://graph.instagram.com';
const fields = [
  'id', 'caption', 'media_type', 'media_product_type', 'media_url', 'thumbnail_url',
  'permalink', 'timestamp', 'like_count', 'comments_count',
  'children{id,media_type,media_url,thumbnail_url}',
].join(',');

export async function readInstagramMedia({ token, version, request = fetch, maxPages = 50 }) {
  if (!token || !/^v\d+\.\d+$/.test(version) || !Number.isSafeInteger(maxPages) || maxPages < 1) {
    throw Error('Set a valid Instagram access token, Graph API version and page limit.');
  }

  async function get(path, parameters) {
    const url = new URL(`/${version}/${path}`, origin);
    url.search = new URLSearchParams(parameters);
    let response;
    let result;
    try {
      response = await request(url, {
        headers: { Authorization: `Bearer ${token}` },
        redirect: 'error',
        signal: AbortSignal.timeout(15000),
      });
      result = await response.json();
    } catch {
      throw Error('Instagram API request failed or returned invalid JSON.');
    }
    if (!response.ok || result?.error) {
      const code = result?.error?.code;
      throw Error(`Instagram API request failed (HTTP ${response.status}${Number.isInteger(code) ? `, Meta ${code}` : ''}).`);
    }
    return result;
  }

  const profile = await get('me', { fields: 'user_id,username,followers_count' });
  const accountId = String(profile?.user_id ?? '');
  if (!/^\d+$/.test(accountId)) throw Error('Instagram returned an invalid account ID.');

  const media = new Map();
  const cursors = new Set();
  let after;
  for (let page = 0; page < maxPages; page++) {
    const parameters = { fields, limit: '50' };
    if (after) parameters.after = after;
    const result = await get(`${accountId}/media`, parameters);
    if (!Array.isArray(result?.data)) throw Error('Instagram returned an invalid media list.');
    for (const item of result.data) {
      if (typeof item?.id !== 'string' || !item.id) throw Error('Instagram returned a media item without an ID.');
      media.set(item.id, item);
    }

    if (!result.paging?.next) return { profile, media: [...media.values()], complete: true };
    after = result.paging.cursors?.after;
    if (typeof after !== 'string' || !after || cursors.has(after)) {
      throw Error('Instagram returned an invalid or repeated pagination cursor.');
    }
    cursors.add(after);
  }
  return { profile, media: [...media.values()], complete: false };
}

export function matchInstagramMedia(media, listings) {
  const productByKey = new Map();
  for (const { platform, records } of listings) {
    for (const { id, source_url } of records) {
      const key = productKey(source_url);
      if (!key || !id) continue;
      const match = { platform, id };
      const matches = productByKey.get(key) ?? [];
      matches.push(match);
      productByKey.set(key, matches);
    }
  }

  return media.map(({ id, caption = '', media_product_type }) => {
    const candidates = new Map();
    for (const url of (caption || '').match(/https:\/\/[^\s<>()\[\]"']+/g) ?? []) {
      const key = productKey(url.replace(/[.,!?]+$/, ''));
      for (const match of productByKey.get(key) ?? []) {
        candidates.set(JSON.stringify([match.platform, match.id]), match);
      }
    }
    const products = [...candidates.values()];
    return { id, type: media_product_type, status: ['unmatched', 'matched'][products.length] ?? 'review', products };
  });
}

function productKey(value) {
  let url;
  try {
    url = new URL(value);
  } catch {
    return null;
  }
  if (url.protocol !== 'https:' || url.username || url.password || url.port) return null;
  const host = url.hostname.replace(/^(?:www|m)\./, '');
  if (host === 'bunjang.co.kr') {
    const id = url.pathname.match(/^\/products\/(\d+)\/?$/)?.[1];
    return id && `bunjang:${id}`;
  }
  if (host === 'fruitsfamily.com') {
    const id = url.pathname.match(/^\/product\/([a-z0-9]+)(?:\/|$)/)?.[1];
    return id && `fruitsfamily:${id}`;
  }
  return null;
}
