const APP_CACHE = 'morpho-app-v4.65';
const DATA_CACHE = 'morpho-data-v4';
const KEEP_CACHES = new Set([APP_CACHE, DATA_CACHE]);
const ASSETS = [
  './manifest.json',
  './icon-192.png'
];
const DATA_FILES = [
  'words_data.js',
  'phrases_data.js',
  'cet6_words_data.js',
  'cet6_phrases_data.js',
  'syn_ant_gloss_map.js',
  'examples_data.js',
  'paraphrase_clusters.js'
];

function isDataAsset(pathname) {
  return DATA_FILES.some((file) => pathname.endsWith(`/${file}`) || pathname === file);
}

// 清理 DATA_CACHE 中同一数据文件的旧查询参数版本（如 ?v=4.4 -> ?v=4.5）
async function pruneOldDataVariants(cache, currentUrl) {
  const keys = await cache.keys();
  await Promise.all(
    keys
      .filter((req) => {
        const reqUrl = new URL(req.url);
        return (
          reqUrl.origin === currentUrl.origin &&
          reqUrl.pathname === currentUrl.pathname &&
          reqUrl.href !== currentUrl.href
        );
      })
      .map((req) => cache.delete(req))
  );
}

// 安装阶段：跳过等待并预缓存基础清单
self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil(
    caches.open(APP_CACHE).then(async (cache) => {
      for (const asset of ASSETS) {
        try {
          await cache.add(asset);
        } catch (_) {}
      }
    })
  );
});

// 激活阶段：保留当前 APP_CACHE 与 DATA_CACHE，仅清理无关旧缓存并立即接管页面
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.filter((key) => !KEEP_CACHES.has(key)).map((key) => caches.delete(key))
      );
    }).then(() => self.clients.claim())
  );
});

// 请求阶段：分流缓存策略
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;

  const url = new URL(e.request.url);

  // 1. 严格放行跨域外部请求与同源同步 API：绝不拦截 /api/*、在线词典音频等
  if (url.origin !== self.location.origin || url.pathname.startsWith('/api/')) {
    return;
  }

  // 2. ★ 核心破除“更新不生效”与后台唤醒白屏：主文档采用带超时保护的 Network-First
  // 在线且网络正常时获取最新部署代码；弱网/手机刚从后台切回时 2.2s 超时立即回退缓存秒开，后台继续静默更新缓存
  if (e.request.mode === 'navigate' || e.request.destination === 'document' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
    let bgPromise = null;
    const responsePromise = caches.open(APP_CACHE).then((cache) => {
      const fetchAndCache = fetch(e.request).then((networkResp) => {
        if (networkResp && networkResp.status === 200) {
          const respClone = networkResp.clone();
          bgPromise = cache.put(e.request, respClone).catch(() => {});
        }
        return networkResp;
      });
      const matchCached = async () =>
        (await cache.match(e.request)) ||
        (await cache.match('./index.html')) ||
        (await cache.match('./')) ||
        Response.error();

      let timer = null;
      const timeoutFallback = new Promise((resolve) => {
        timer = setTimeout(() => {
          timer = null;
          matchCached().then((cached) => {
            if (cached && cached.type !== 'error') {
              resolve(cached);
            } else {
              fetchAndCache.then(resolve).catch(() => resolve(cached));
            }
          });
        }, 2200);
      });

      return Promise.race([
        fetchAndCache.finally(() => { if (timer) { clearTimeout(timer); timer = null; } }).catch(() => matchCached()),
        timeoutFallback
      ]).then((resp) => {
        if (!bgPromise) bgPromise = fetchAndCache.catch(() => {});
        return resp;
      });
    });
    e.respondWith(responsePromise);
    e.waitUntil(responsePromise.then(() => bgPromise).catch(() => {}));
    return;
  }

  // 3. 大型词库/词组 JS 文件采用 Cache-First（DATA_CACHE，按含 ?v= 的完整 URL 命中）
  // 未变更时零网络请求秒开；版本查询参数变更时自动拉新并清理同文件旧变体
  if (isDataAsset(url.pathname)) {
    // 尊重显式 no-store 探测（如自动自愈探测 ./words_data.js），避免误删已缓存的带版本号文件
    if (e.request.cache === 'no-store') return;

    let bgPromise = null;
    const responsePromise = caches.open(DATA_CACHE).then(async (cache) => {
      const cached = await cache.match(e.request);
      if (cached) {
        return cached;
      }

      try {
        const networkResp = await fetch(e.request);
        if (networkResp && networkResp.status === 200) {
          const respClone = networkResp.clone();
          bgPromise = cache
            .put(e.request, respClone)
            .then(() => pruneOldDataVariants(cache, url))
            .catch(() => {});
        }
        return networkResp;
      } catch (_) {
        return (await cache.match(e.request, { ignoreSearch: true })) || Response.error();
      }
    });
    e.respondWith(responsePromise);
    e.waitUntil(responsePromise.then(() => bgPromise).catch(() => {}));
    return;
  }

  // 4. 其余小型静态资源（manifest、图标、字体等）采用 Stale-While-Revalidate 策略（APP_CACHE）
  let bgPromise = null;
  const responsePromise = caches.open(APP_CACHE).then((cache) =>
    cache.match(e.request).then((cached) => {
      const fetchPromise = fetch(e.request)
        .then((networkResp) => {
          if (networkResp && networkResp.status === 200) {
            const respClone = networkResp.clone();
            const putPromise = cache.put(e.request, respClone).catch(() => {});
            if (cached) {
              return putPromise.then(() => networkResp);
            }
            bgPromise = putPromise;
          }
          return networkResp;
        })
        .catch(() => cached || Response.error());

      if (cached) {
        bgPromise = fetchPromise;
        return cached;
      }
      return fetchPromise;
    })
  );
  e.respondWith(responsePromise);
  e.waitUntil(responsePromise.then(() => bgPromise).catch(() => {}));
});
