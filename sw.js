// とやま新店ナビ Service Worker (PWA化 & オフラインキャッシュ)
// ※キャッシュ名を v3 に変更して、古い画面（操作デモボタン付き）を強制削除します
const CACHE_NAME = 'toyama-new-stores-v3';
const URLS_TO_CACHE = [
  './',
  './index.html',
  './manifest.json'
];

// インストール時に基本ファイルをキャッシュ
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(URLS_TO_CACHE);
    })
  );
  self.skipWaiting();
});

// 古いキャッシュを削除
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames
          .filter((name) => name !== CACHE_NAME)
          .map((name) => caches.delete(name))
      );
    })
  );
  self.clients.claim();
});

// 通信時はキャッシュを優先し、なければネットワークから取得
self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request).then((response) => {
      return response || fetch(event.request);
    })
  );
});
