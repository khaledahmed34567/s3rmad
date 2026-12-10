/* Sarmad Learning — payments client (sandbox-ready, safe to ship dark).
 *
 * Loads nothing until a gateway button is clicked, and does nothing at all if
 * window.SARMAD_PAY.enabled is false. The existing Tam transfer + receipt flow
 * is untouched: this file only adds two buttons above it.
 *
 * Wire-up: set window.SARMAD_PAY = { enabled: true, worker: 'https://<worker>' }
 * in the page before this file loads. No key, no secret, no provider id here:
 * the browser only ever receives a redirect URL.
 */
(function () {
  var cfg = (window.SARMAD_PAY = window.SARMAD_PAY || { enabled: false, worker: '' });
  var PENDING_KEY = 'sarmad.pay.pending';

  function authToken() {
    // Pages that keep their own Firebase handle pass getToken in the config;
    // otherwise use the global one. No token, no payment.
    if (typeof cfg.getToken === 'function') return Promise.resolve(cfg.getToken());
    var u = window.fbAuth && window.fbAuth.currentUser;
    return u ? u.getIdToken() : Promise.resolve(null);
  }

  function remember(item, orderId, gateway) {
    try {
      localStorage.setItem(PENDING_KEY, JSON.stringify({ item: item, orderId: orderId, gateway: gateway, at: Date.now() }));
    } catch (e) {}
  }

  function pending() {
    try {
      var raw = localStorage.getItem(PENDING_KEY);
      if (!raw) return null;
      var p = JSON.parse(raw);
      if (!p || Date.now() - p.at > 24 * 3600 * 1000) return null;
      return p;
    } catch (e) {
      return null;
    }
  }

  function clearPending() {
    try {
      localStorage.removeItem(PENDING_KEY);
    } catch (e) {}
  }

  /** Open a hosted checkout for one item on one gateway. */
  function pay(opts) {
    if (!cfg.enabled || !cfg.worker) return Promise.reject(new Error('payments disabled'));
    var item = opts.item;
    var gateway = opts.gateway;
    if (!item || !gateway) return Promise.reject(new Error('item and gateway are required'));
    return authToken().then(function (token) {
      if (!token) throw new Error('sign in first');
      return fetch(cfg.worker + '/v1/checkout', {
        method: 'POST',
        headers: { 'content-type': 'application/json', authorization: 'Bearer ' + token },
        body: JSON.stringify({
          merchant: 'learning',
          item: item,
          gatewayId: gateway,
          returnUrl: location.origin + location.pathname + '?paid=1',
          cancelUrl: location.href,
          source: 'site',
        }),
      });
    }).then(function (r) {
      return r.json().then(function (j) {
        if (!r.ok || !j.redirectUrl) throw new Error((j && j.error) || 'could not open the payment page');
        remember(item, j.orderId, gateway);
        location.href = j.redirectUrl;
        return j;
      });
    });
  }

  /** After the provider sends the buyer back, confirm the order really is paid. */
  function onReturn() {
    var p = pending();
    if (!p || !cfg.enabled || !cfg.worker) return Promise.resolve(null);
    return authToken().then(function (token) {
      if (!token) return null;
      return fetch(cfg.worker + '/v1/order/' + encodeURIComponent(p.orderId), { headers: { authorization: 'Bearer ' + token } })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (o) {
          if (o && (o.status === 'paid' || o.status === 'refunded')) clearPending();
          return o || null;
        });
    }).catch(function () { return null; });
  }

  window.SarmadPay = { pay: pay, onReturn: onReturn, pending: pending, config: cfg };
})();
