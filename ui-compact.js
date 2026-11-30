/* LiveCore AI — giao diện gọn: chỉ hiện phần cần thiết, phần giải thích/chi tiết
   thu gọn lại, bấm mới mở ra. Chạy lại tự động mỗi khi app vẽ lại nội dung. */
(function () {
  'use strict';
  var LONG = 90;            // đoạn chữ phụ dài hơn mức này thì thu gọn còn 1 dòng
  var LIST_LIMIT = { '#pBanner': 2, '#scanOut .scanMain > .stack:last-child': 4 };

  function btn(label, cls) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'cx-more ' + (cls || '');
    b.textContent = label;
    b.setAttribute('aria-expanded', 'false');
    return b;
  }

  /* 1. Đoạn hướng dẫn/giải thích dài → 1 dòng + "Xem thêm" */
  function clampText(root) {
    root.querySelectorAll('.panel p.small.muted, .panel div.small.muted, .panel p.muted, .panel p.lead, .panel .lead').forEach(function (el) {
      if (el.dataset.cx || el.closest('.find, table, .popover, .hud, .lb, .cx-keep')) return;
      if (!el.offsetParent || el.textContent.trim().length <= LONG) return;
      el.classList.add('cx-clamp');
      if (el.scrollHeight <= el.clientHeight + 2) { el.classList.remove('cx-clamp'); return; }  // vừa 1 dòng thì để nguyên
      el.dataset.cx = '1';
      var b = btn('Xem thêm');
      b.addEventListener('click', function () {
        var open = el.classList.toggle('cx-open');
        b.textContent = open ? 'Thu gọn' : 'Xem thêm';
        b.setAttribute('aria-expanded', open);
      });
      el.after(b);
    });
  }

  /* 2. Thẻ cảnh báo: giữ tiêu đề + câu nên sửa; căn cứ pháp lý và phần dài ẩn sau "Chi tiết" */
  function compactFinds(root) {
    root.querySelectorAll('.panel .find').forEach(function (f) {
      if (f.dataset.cx || f.closest('.hud')) return;
      var ref = f.querySelector('.ref');
      var fix = f.querySelector('.fix');
      var longFix = fix && fix.textContent.trim().length > 120;
      if (!ref && !longFix) return;
      f.dataset.cx = '1';
      f.classList.add('cx-find');
      if (longFix) fix.classList.add('cx-clamp2');
      var b = btn(ref ? 'Căn cứ & chi tiết' : 'Xem thêm', 'cx-inline');
      b.addEventListener('click', function () {
        var open = f.classList.toggle('cx-open');
        b.textContent = open ? 'Thu gọn' : (ref ? 'Căn cứ & chi tiết' : 'Xem thêm');
        b.setAttribute('aria-expanded', open);
      });
      if (ref) ref.before(b); else fix.after(b);
    });
  }

  /* 3. Danh sách dài → hiện vài mục đầu, còn lại "Xem thêm N mục" */
  function limitLists(root) {
    Object.keys(LIST_LIMIT).forEach(function (sel) {
      root.querySelectorAll(sel).forEach(function (box) {
        var items = Array.prototype.filter.call(box.children, function (c) { return !c.classList.contains('cx-more'); });
        var max = LIST_LIMIT[sel];
        if (box.querySelector(':scope > .cx-more') || items.length <= max + 1) return;
        var extra = items.slice(max);
        extra.forEach(function (c) { c.classList.add('cx-hide'); });
        var b = btn('Xem thêm ' + extra.length + ' mục', 'cx-list');
        b.addEventListener('click', function () {
          var open = b.getAttribute('aria-expanded') !== 'true';
          extra.forEach(function (c) { c.classList.toggle('cx-hide', !open); });
          b.textContent = open ? 'Thu gọn' : 'Xem thêm ' + extra.length + ' mục';
          b.setAttribute('aria-expanded', open);
        });
        box.appendChild(b);
      });
    });
  }

  /* 4. Checklist: chỉ hiện mục chưa đạt, mục đã đạt gom lại */
  function compactChecklist(root) {
    root.querySelectorAll('.panel .box').forEach(function (box) {
      if (box.dataset.cxck) return;
      var rows = box.querySelectorAll(':scope > .chk');
      if (rows.length < 4) return;
      var done = Array.prototype.filter.call(rows, function (r) { return r.querySelector('.dot.ok'); });
      if (!done.length || done.length === rows.length) return;
      box.dataset.cxck = '1';
      done.forEach(function (r) { r.classList.add('cx-hide'); });
      var b = btn('✓ ' + done.length + ' mục đã đạt — xem', 'cx-list');
      b.addEventListener('click', function () {
        var open = b.getAttribute('aria-expanded') !== 'true';
        done.forEach(function (r) { r.classList.toggle('cx-hide', !open); });
        b.textContent = open ? 'Ẩn mục đã đạt' : '✓ ' + done.length + ' mục đã đạt — xem';
        b.setAttribute('aria-expanded', open);
      });
      box.appendChild(b);
    });
  }

  /* 5. Tiêu chí chưa có dữ liệu: bỏ dòng giải thích lặp lại, để trong tooltip */
  function quietNA(root) {
    root.querySelectorAll('#bars .bar').forEach(function (bar) {
      if (bar.dataset.cx) return;
      var hint = bar.lastElementChild;
      if (!hint || hint.classList.contains('t') || hint.textContent.indexOf('Không đủ dữ liệu') !== 0) return;
      bar.dataset.cx = '1';
      bar.classList.add('cx-na');
      bar.title = hint.textContent.trim();
    });
  }

  function run() {
    var root = document;
    try { clampText(root); compactFinds(root); limitLists(root); compactChecklist(root); quietNA(root); } catch (e) { /* không chặn app */ }
  }
  var queued = false;
  function schedule() { if (queued) return; queued = true; requestAnimationFrame(function () { queued = false; run(); }); }
  new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'open'] });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
