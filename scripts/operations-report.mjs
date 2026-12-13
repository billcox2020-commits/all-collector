import { readFile } from 'node:fs/promises';
import { renderDashboard } from './operations-dashboard.mjs';
import { matchInstagramMedia, readInstagramMedia } from './instagram-media.mjs';

async function readData(file) {
  return JSON.parse(await readFile(new URL(`../data/${file}.json`, import.meta.url), 'utf8'));
}

const present = value => typeof value === 'string' && value.trim().length > 0;
const fields = {
  title: record => present(record.title),
  price: record => Number.isSafeInteger(record.price_krw) && record.price_krw > 0,
  size: record => present(record.size),
  image: record => present(record.image) || Array.isArray(record.gallery) && record.gallery.some(present),
  description: record => present(record.description) && record.description !== '번개장터 올콜렉터 상점에서 자동 수집.',
};

function summarize({ platform, records, snapshot }) {
  const counts = { for_sale: 0, reserved: 0, sold: 0, archive: 0, unknown: 0 };
  const missing = Object.fromEntries(Object.keys(fields).map(field => [field, 0]));
  const ids = new Map();
  const titles = new Map();
  for (const record of records) {
    const status = Object.hasOwn(counts, record.status) ? record.status : 'unknown';
    counts[status]++;
    for (const [field, valid] of Object.entries(fields)) {
      if (!valid(record)) missing[field]++;
    }
    if (present(record.id)) ids.set(record.id, (ids.get(record.id) ?? 0) + 1);
    if (present(record.title)) {
      const title = record.title.normalize('NFKC').trim().replace(/\s+/g, ' ').toLowerCase();
      if (!titles.has(title)) titles.set(title, []);
      titles.get(title).push(record.id ?? null);
    }
  }
  return {
    platform, snapshot, total: records.length, counts, missing,
    duplicateIds: [...ids].filter(([, count]) => count > 1).map(([id]) => id),
    possibleDuplicates: [...titles.values()].filter(group => group.length > 1),
  };
}

try {
  const [bunjang, fruits, personal, changes] = await Promise.all(
    ['bunjang-active', 'fruitsfamily', 'personal-posts', 'admin-overrides'].map(readData)
  );
  const listings = [
    { platform: 'bunjang', records: bunjang.items, snapshot: bunjang.generated_at },
    { platform: 'fruitsfamily', records: fruits.records, snapshot: fruits.collected_at },
    { platform: 'personal', records: personal.items, snapshot: null },
  ];
  const report = {
    generatedAt: new Date().toISOString(),
    inventory: listings.map(summarize),
    hiddenByAdmin: Array.isArray(changes.hidden_ids) ? changes.hidden_ids.length : 0,
    instagram: { status: 'not_requested' },
  };
  if (process.argv.includes('--instagram')) {
    try {
      const { profile, media, complete } = await readInstagramMedia({
        token: process.env.INSTAGRAM_ACCESS_TOKEN,
        version: process.env.INSTAGRAM_GRAPH_VERSION,
      });
      const matches = matchInstagramMedia(media, listings);
      report.instagram = {
        status: complete ? 'complete' : 'partial',
        profile,
        mediaCount: media.length,
        matches,
        media: media.map(({ id, permalink, timestamp, media_type, media_product_type, like_count, comments_count }) =>
          ({ id, permalink, timestamp, media_type, media_product_type, like_count, comments_count })),
      };
    } catch (error) {
      report.instagram = { status: 'failed', error: error.message };
      process.exitCode = 1;
    }
  }
  console.log(process.argv.includes('--html') ? renderDashboard(report) : JSON.stringify(report, null, 2));
} catch {
  console.error('Could not read or summarize the saved inventory snapshots.');
  process.exitCode = 1;
}
