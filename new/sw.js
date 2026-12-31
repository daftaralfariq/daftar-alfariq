/* Room Service — service worker: يستقبل إشعارات المدير ويعرضها */
self.addEventListener('install', function (e) { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });

self.addEventListener('push', function (event) {
  var data = {};
  try { data = event.data ? event.data.json() : {}; } catch (err) {
    data = { title: 'Room Service', body: event.data ? event.data.text() : '' };
  }
  var title = data.title || 'Room Service';
  var opts = {
    body: data.body || '',
    tag: data.tag || undefined,
    dir: 'rtl',
    lang: 'ar',
    data: { url: data.url || './' },
    icon: undefined,
    badge: undefined
  };
  event.waitUntil((async function () {
    await self.registration.showNotification(title, opts);
    // إثبات إن الإشعار وصل فعلًا (مش مجرد إن الاشتراك متسجل)
    try {
      if (data.receipt && data.receipt.url) {
        await fetch(data.receipt.url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ p_team: data.receipt.team || '', p_tag: data.tag || '' })
        });
      }
    } catch (err) {}
  })());
});

self.addEventListener('notificationclick', function (event) {
  event.notification.close();
  var url = (event.notification.data && event.notification.data.url) || './';
  event.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (list) {
    for (var i = 0; i < list.length; i++) {
      if (list[i].url.indexOf('/daftar-alfariq/new/') >= 0 && 'focus' in list[i]) return list[i].focus();
    }
    return self.clients.openWindow(url);
  }));
});
