/**
 * MorphoSyntax Pro — Cloudflare Workers + D1 Incremental Cross-Device Sync API
 *
 * Endpoints:
 *   GET  /api/health  — Liveness & configuration check (no secret leak)
 *   GET  /api/state   — Pull meta + words (supports ?since=<ver> delta & strong/weak If-None-Match)
 *   PUT  /api/state   — Atomic optimistic-lock upsert for meta + deduplicated word_stats
 *   *    /api/*       — Explicit JSON 404
 *   *    /*           — Static assets via env.ASSETS with X-Robots-Tag & HTML/SW no-cache
 *
 * Multi-user extensibility:
 *   - Default (single-user): secret env.SYNC_PASSCODE -> user_id = "default"
 *   - Optional (multi-user): secret env.USER_PASSCODES (JSON object { "<passcode>": "<userId>" })
 *     or future Cloudflare Access / OAuth JWT `sub` inside resolveUser().
 *
 * Secrets (never hardcode):
 *   wrangler secret put SYNC_PASSCODE
 */

const DEFAULT_USER_ID = 'default';
const MAX_REQUEST_BYTES = 2 * 1024 * 1024; // 2 MiB real (decompressed) body limit
const MAX_META_BYTES = 512 * 1024;         // 512 KiB meta_json limit
const MAX_WORDS_PER_PUT = 1000;            // Safety cap per PUT (client chunks at 400)
const MAX_WORD_KEY_LEN = 120;
const MAX_WORD_JSON_BYTES = 4096;
const D1_BATCH_CHUNK = 200;

const ROBOTS_HEADER = 'noindex, nofollow, noarchive';

const encoder = new TextEncoder();

function logEvent(level, payload) {
  const entry = { ts: new Date().toISOString(), level, ...payload };
  if (level === 'error') console.error(JSON.stringify(entry));
  else if (level === 'warn') console.warn(JSON.stringify(entry));
  else console.log(JSON.stringify(entry));
}

function jsonResponse(body, status = 200, extraHeaders = {}) {
  const headers = new Headers({
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Robots-Tag': ROBOTS_HEADER,
    ...extraHeaders
  });
  return new Response(JSON.stringify(body), { status, headers });
}

function normalizeEtagValue(raw) {
  if (!raw || typeof raw !== 'string') return '';
  return raw.trim().replace(/^W\//i, '').trim();
}

export function matchesEtag(ifNoneMatchHeader, etag) {
  if (!ifNoneMatchHeader || !etag) return false;
  const target = normalizeEtagValue(etag);
  if (!target) return false;
  return ifNoneMatchHeader
    .split(',')
    .map((part) => normalizeEtagValue(part))
    .includes(target);
}

async function sha256Bytes(value) {
  return new Uint8Array(await crypto.subtle.digest('SHA-256', encoder.encode(String(value))));
}

function timingSafeEqualBytes(a, b) {
  if (!a || !b || a.byteLength !== b.byteLength) return false;
  if (typeof crypto.subtle.timingSafeEqual === 'function') {
    return crypto.subtle.timingSafeEqual(a, b);
  }
  let diff = 0;
  for (let i = 0; i < a.byteLength; i++) diff |= a[i] ^ b[i];
  return diff === 0;
}

function extractSyncKey(request) {
  const headerKey = request.headers.get('X-Sync-Key');
  if (headerKey && headerKey.trim()) return headerKey.trim();
  const auth = request.headers.get('Authorization') || '';
  const match = auth.match(/^Bearer\s+(.+)$/i);
  if (match && match[1].trim()) return match[1].trim();
  return '';
}

function getAuthConfigStatus(env) {
  const hasSingle = typeof env.SYNC_PASSCODE === 'string' && env.SYNC_PASSCODE.length > 0;
  let hasMulti = false;
  if (typeof env.USER_PASSCODES === 'string' && env.USER_PASSCODES.trim().startsWith('{')) {
    try {
      const parsed = JSON.parse(env.USER_PASSCODES);
      hasMulti = parsed && typeof parsed === 'object' && Object.keys(parsed).length > 0;
    } catch (_) {
      hasMulti = false;
    }
  }
  return {
    configured: hasSingle || hasMulti,
    mode: hasMulti ? (hasSingle ? 'hybrid' : 'multi') : (hasSingle ? 'single' : 'unconfigured'),
    hasSingle,
    hasMulti
  };
}

/**
 * Multi-user-ready auth resolver.
 * Replace or extend this function when integrating Cloudflare Access / OAuth JWT (`sub`).
 */
async function resolveUser(request, env) {
  const status = getAuthConfigStatus(env);
  if (!status.configured) {
    logEvent('error', { event: 'auth_unconfigured', route: '/api/state' });
    return {
      ok: false,
      status: 500,
      error: 'SYNC_PASSCODE is not configured on Worker'
    };
  }

  const provided = extractSyncKey(request);
  if (!provided) {
    return { ok: false, status: 401, error: 'Missing X-Sync-Key header' };
  }

  const providedHash = await sha256Bytes(provided);

  // 1. Optional multi-user table: USER_PASSCODES JSON secret { "<passcode>": "<user_id>" }
  let matchedUserId = null;
  if (status.hasMulti) {
    let map = null;
    try {
      map = JSON.parse(env.USER_PASSCODES);
    } catch (e) {
      logEvent('error', { event: 'invalid_user_passcodes_json', message: String(e?.message || e) });
      return { ok: false, status: 500, error: 'Invalid USER_PASSCODES configuration' };
    }
    const entries = Object.entries(map || {});
    for (const [passcode, uid] of entries) {
      if (typeof passcode !== 'string' || !passcode || typeof uid !== 'string' || !uid.trim()) continue;
      const expectedHash = await sha256Bytes(passcode);
      if (timingSafeEqualBytes(providedHash, expectedHash)) {
        matchedUserId = uid.trim().slice(0, 64);
      }
    }
  }

  // 2. Single-user default passcode -> user_id = 'default'
  if (!matchedUserId && status.hasSingle) {
    const expectedHash = await sha256Bytes(env.SYNC_PASSCODE);
    if (timingSafeEqualBytes(providedHash, expectedHash)) {
      matchedUserId = DEFAULT_USER_ID;
    }
  }

  if (!matchedUserId) {
    return { ok: false, status: 403, error: 'Invalid sync passcode' };
  }

  return { ok: true, userId: matchedUserId, mode: status.mode };
}

/**
 * Stream-bounded body reader (guards against spoofed Content-Length & gzip bombs).
 */
async function readJsonWithLimit(request, maxBytes = MAX_REQUEST_BYTES) {
  if (!request.body) {
    return { ok: false, status: 400, error: 'Empty request body' };
  }

  const encoding = (request.headers.get('X-Payload-Encoding') || '').trim().toLowerCase();
  if (encoding && encoding !== 'gzip' && encoding !== 'identity') {
    return { ok: false, status: 400, error: `Unsupported X-Payload-Encoding: ${encoding}` };
  }

  let stream = request.body;
  if (encoding === 'gzip') {
    try {
      stream = request.body.pipeThrough(new DecompressionStream('gzip'));
    } catch (_) {
      return { ok: false, status: 400, error: 'Invalid gzip payload stream' };
    }
  }

  const reader = stream.getReader();
  const chunks = [];
  let totalBytes = 0;

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      if (!value) continue;
      totalBytes += value.byteLength;
      if (totalBytes > maxBytes) {
        try { await reader.cancel(); } catch (_) {}
        return { ok: false, status: 413, error: `Payload exceeds ${maxBytes} bytes limit` };
      }
      chunks.push(value);
    }
  } catch (err) {
    return { ok: false, status: 400, error: `Failed to read request body: ${err?.message || 'stream error'}` };
  } finally {
    try { reader.releaseLock(); } catch (_) {}
  }

  const merged = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    merged.set(chunk, offset);
    offset += chunk.byteLength;
  }

  let parsed;
  try {
    const text = new TextDecoder().decode(merged);
    parsed = JSON.parse(text);
  } catch (_) {
    return { ok: false, status: 400, error: 'Invalid JSON body' };
  }

  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    return { ok: false, status: 400, error: 'Body must be a JSON object' };
  }

  return { ok: true, data: parsed, bytes: totalBytes };
}

function makeEtag(version) {
  return `"v${version}"`;
}

function isPlainObject(v) {
  return Boolean(v) && typeof v === 'object' && !Array.isArray(v);
}

function sanitizeWordKey(raw) {
  if (typeof raw !== 'string') return '';
  const key = raw.trim().toLowerCase();
  if (!key || key.length > MAX_WORD_KEY_LEN) return '';
  return key;
}

async function fetchUserSnapshot(db, userId, sinceVersion = 0) {
  const metaRow = await db
    .prepare('SELECT version, updated_at, meta_json FROM sync_meta WHERE user_id = ?')
    .bind(userId)
    .first();

  if (!metaRow) {
    return { exists: false, version: 0, updatedAt: 0, meta: null, words: {} };
  }

  let meta = {};
  try {
    meta = JSON.parse(metaRow.meta_json || '{}');
  } catch (_) {
    meta = {};
  }

  const useDelta = Number.isInteger(sinceVersion) && sinceVersion > 0 && sinceVersion <= metaRow.version;
  let wordRows;
  if (useDelta) {
    wordRows = await db
      .prepare('SELECT word, data_json FROM word_stats WHERE user_id = ? AND sync_ver > ?')
      .bind(userId, sinceVersion)
      .all();
  } else {
    wordRows = await db
      .prepare('SELECT word, data_json FROM word_stats WHERE user_id = ?')
      .bind(userId)
      .all();
  }

  const words = {};
  for (const row of (wordRows?.results || [])) {
    if (!row?.word) continue;
    try {
      words[row.word] = JSON.parse(row.data_json);
    } catch (_) {}
  }

  return {
    exists: true,
    version: metaRow.version,
    updatedAt: metaRow.updated_at,
    mode: useDelta ? 'delta' : 'full',
    sinceVersion: useDelta ? sinceVersion : 0,
    meta,
    words
  };
}

function validateAndNormalizeWords(rawWords) {
  if (rawWords === undefined || rawWords === null) {
    return { ok: true, entries: [] };
  }
  if (!isPlainObject(rawWords)) {
    return { ok: false, status: 400, error: '`words` must be an object map' };
  }
  const keys = Object.keys(rawWords);
  if (keys.length > MAX_WORDS_PER_PUT) {
    return { ok: false, status: 413, error: `Too many words in one PUT (max ${MAX_WORDS_PER_PUT})` };
  }

  const entries = [];
  for (const rawKey of keys) {
    const key = sanitizeWordKey(rawKey);
    if (!key) continue;
    const stat = rawWords[rawKey];
    if (!isPlainObject(stat)) continue;
    const dataJson = JSON.stringify(stat);
    if (encoder.encode(dataJson).byteLength > MAX_WORD_JSON_BYTES) {
      return { ok: false, status: 413, error: `Word stat too large for "${key}"` };
    }
    const lastReviewed = Number.isFinite(Number(stat.lastReviewed)) ? Math.max(0, Math.floor(Number(stat.lastReviewed))) : 0;
    entries.push({ word: key, lastReviewed, dataJson });
  }
  return { ok: true, entries };
}

async function runWordUpserts(db, userId, syncVer, entries) {
  for (let i = 0; i < entries.length; i += D1_BATCH_CHUNK) {
    const slice = entries.slice(i, i + D1_BATCH_CHUNK);
    const stmts = slice.map((item) =>
      db
        .prepare(
          `INSERT INTO word_stats (user_id, word, sync_ver, last_reviewed, data_json)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(user_id, word) DO UPDATE SET
             sync_ver = excluded.sync_ver,
             last_reviewed = excluded.last_reviewed,
             data_json = excluded.data_json`
        )
        .bind(userId, item.word, syncVer, item.lastReviewed, item.dataJson)
    );
    await db.batch(stmts);
  }
}

async function handleGetState(request, env, url) {
  const auth = await resolveUser(request, env);
  if (!auth.ok) return jsonResponse({ error: auth.error }, auth.status);

  const sinceRaw = url.searchParams.get('since');
  const sinceParsed = sinceRaw !== null && /^\d+$/.test(sinceRaw) ? parseInt(sinceRaw, 10) : 0;

  const metaRow = await env.DB
    .prepare('SELECT version, updated_at FROM sync_meta WHERE user_id = ?')
    .bind(auth.userId)
    .first();

  if (!metaRow) {
    return jsonResponse(
      { exists: false, version: 0, updatedAt: 0, mode: 'full', sinceVersion: 0, meta: null, words: {} },
      200,
      { ETag: makeEtag(0) }
    );
  }

  const etag = makeEtag(metaRow.version);
  const ifNoneMatch = request.headers.get('If-None-Match');
  if (matchesEtag(ifNoneMatch, etag)) {
    return new Response(null, {
      status: 304,
      headers: {
        ETag: etag,
        'Cache-Control': 'no-store',
        'X-Robots-Tag': ROBOTS_HEADER
      }
    });
  }

  const snap = await fetchUserSnapshot(env.DB, auth.userId, sinceParsed);
  logEvent('info', {
    event: 'state_get',
    userId: auth.userId,
    version: snap.version,
    mode: snap.mode,
    wordCount: Object.keys(snap.words).length
  });
  return jsonResponse(snap, 200, { ETag: makeEtag(snap.version) });
}

async function handlePutState(request, env) {
  const auth = await resolveUser(request, env);
  if (!auth.ok) return jsonResponse({ error: auth.error }, auth.status);

  const bodyRes = await readJsonWithLimit(request, MAX_REQUEST_BYTES);
  if (!bodyRes.ok) return jsonResponse({ error: bodyRes.error }, bodyRes.status);

  const body = bodyRes.data;
  const force = body.force === true;
  const rawBaseVersion = body.baseVersion;
  const baseVersion = Number.isInteger(rawBaseVersion) && rawBaseVersion >= 0 ? rawBaseVersion : null;
  if (baseVersion === null && !force) {
    return jsonResponse({ error: 'baseVersion must be a non-negative integer' }, 400);
  }

  let metaJson = null;
  if (body.meta !== undefined && body.meta !== null) {
    if (!isPlainObject(body.meta)) {
      return jsonResponse({ error: '`meta` must be an object' }, 400);
    }
    metaJson = JSON.stringify(body.meta);
    if (encoder.encode(metaJson).byteLength > MAX_META_BYTES) {
      return jsonResponse({ error: `meta exceeds ${MAX_META_BYTES} bytes limit` }, 413);
    }
  }

  const wordsRes = validateAndNormalizeWords(body.words);
  if (!wordsRes.ok) return jsonResponse({ error: wordsRes.error }, wordsRes.status);
  const wordEntries = wordsRes.entries;

  const now = Date.now();
  let newVersion = 0;

  if (force) {
    const row = metaJson !== null
      ? await env.DB
          .prepare(
            `INSERT INTO sync_meta (user_id, version, updated_at, meta_json)
             VALUES (?, 1, ?, ?)
             ON CONFLICT(user_id) DO UPDATE SET
               version = sync_meta.version + 1,
               updated_at = excluded.updated_at,
               meta_json = excluded.meta_json
             RETURNING version`
          )
          .bind(auth.userId, now, metaJson)
          .first()
      : await env.DB
          .prepare(
            `INSERT INTO sync_meta (user_id, version, updated_at, meta_json)
             VALUES (?, 1, ?, '{}')
             ON CONFLICT(user_id) DO UPDATE SET
               version = sync_meta.version + 1,
               updated_at = excluded.updated_at
             RETURNING version`
          )
          .bind(auth.userId, now)
          .first();
    newVersion = row?.version || 0;
  } else if (baseVersion === 0) {
    const ins = await env.DB
      .prepare(
        `INSERT INTO sync_meta (user_id, version, updated_at, meta_json)
         VALUES (?, 1, ?, ?)
         ON CONFLICT(user_id) DO NOTHING`
      )
      .bind(auth.userId, now, metaJson ?? '{}')
      .run();

    if (!ins?.meta || ins.meta.changes === 0) {
      const remote = await fetchUserSnapshot(env.DB, auth.userId, 0);
      return jsonResponse({ conflict: true, ...remote }, 409, { ETag: makeEtag(remote.version) });
    }
    newVersion = 1;
  } else {
    const upd = metaJson !== null
      ? await env.DB
          .prepare(
            `UPDATE sync_meta
             SET version = version + 1, updated_at = ?, meta_json = ?
             WHERE user_id = ? AND version = ?
             RETURNING version`
          )
          .bind(now, metaJson, auth.userId, baseVersion)
          .first()
      : await env.DB
          .prepare(
            `UPDATE sync_meta
             SET version = version + 1, updated_at = ?
             WHERE user_id = ? AND version = ?
             RETURNING version`
          )
          .bind(now, auth.userId, baseVersion)
          .first();

    if (!upd || !upd.version) {
      const remote = await fetchUserSnapshot(env.DB, auth.userId, 0);
      return jsonResponse({ conflict: true, ...remote }, 409, { ETag: makeEtag(remote.version) });
    }
    newVersion = upd.version;
  }

  if (wordEntries.length > 0) {
    await runWordUpserts(env.DB, auth.userId, newVersion, wordEntries);
  }

  logEvent('info', {
    event: 'state_put',
    userId: auth.userId,
    version: newVersion,
    baseVersion,
    force,
    hasMeta: metaJson !== null,
    wordCount: wordEntries.length,
    bytes: bodyRes.bytes
  });

  return jsonResponse(
    { ok: true, version: newVersion, updatedAt: now, savedWords: wordEntries.length },
    200,
    { ETag: makeEtag(newVersion) }
  );
}

async function handleStaticAsset(request, env, url) {
  if (!env.ASSETS || typeof env.ASSETS.fetch !== 'function') {
    return jsonResponse({ error: 'ASSETS binding not configured' }, 500);
  }
  const resp = await env.ASSETS.fetch(request);
  const headers = new Headers(resp.headers);
  headers.set('X-Robots-Tag', ROBOTS_HEADER);

  const p = url.pathname;
  const contentType = headers.get('Content-Type') || '';
  if (
    p === '/' ||
    p.endsWith('.html') ||
    p.endsWith('/sw.js') ||
    p === '/sw.js' ||
    p.endsWith('/manifest.json') ||
    contentType.includes('text/html')
  ) {
    headers.set('Cache-Control', 'no-cache');
  }

  return new Response(resp.body, {
    status: resp.status,
    statusText: resp.statusText,
    headers
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const pathname = url.pathname;

    try {
      if (pathname === '/api/health') {
        if (request.method !== 'GET') {
          return jsonResponse({ error: 'Method Not Allowed' }, 405, { Allow: 'GET' });
        }
        const authStatus = getAuthConfigStatus(env);
        return jsonResponse({
          ok: true,
          configured: authStatus.configured,
          mode: authStatus.mode,
          multiUserReady: true
        });
      }

      if (pathname === '/api/state') {
        if (request.method === 'GET') {
          return await handleGetState(request, env, url);
        }
        if (request.method === 'PUT') {
          return await handlePutState(request, env);
        }
        return jsonResponse({ error: 'Method Not Allowed' }, 405, { Allow: 'GET, PUT' });
      }

      if (pathname.startsWith('/api/')) {
        return jsonResponse({ error: 'Not Found' }, 404);
      }

      return await handleStaticAsset(request, env, url);
    } catch (err) {
      logEvent('error', {
        event: 'unhandled_error',
        path: pathname,
        method: request.method,
        message: String(err?.message || err)
      });
      return jsonResponse({ error: 'Internal Server Error' }, 500);
    }
  }
};
