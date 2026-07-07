// intercept.js - v6: 自动识别当前博主 + 手动切换
(function() {
  'use strict';

  var SEEN_MP3 = new Set();
  var count = 0;
  var lastModalId = '';
  // 从当前页面 URL 自动检测博主，可被 bridge 覆盖
  var TARGET_SECUID = detectSecUid();
  var TARGET_NICKNAME = '';

  function detectSecUid() {
    var m = location.pathname.match(/\/user\/(MS4wLj[A-Za-z0-9_=-]+)/);
    return m ? m[1] : '';
  }

  // 接收 bridge 消息（去重列表 + 博主切换）
  window.addEventListener('message', function(e) {
    if (!e.data) return;
    if (e.data.type === '_DY_SEEN_INIT' && Array.isArray(e.data.urls)) {
      e.data.urls.forEach(function(u) { SEEN_MP3.add(u); });
    }
    if (e.data.type === '_DY_SET_TARGET') {
      TARGET_SECUID = e.data.secUid || '';
      TARGET_NICKNAME = e.data.nickname || '';
      console.log('[DouyinExt] 目标博主: ' + (TARGET_NICKNAME || TARGET_SECUID || '全部'));
    }
  });

  // Toast 提示
  var _toastTimer = null;
  function showToast(msg) {
    var toast = document.getElementById('_dy_ext_toast');
    if (!toast) {
      toast = document.createElement('div');
      toast.id = '_dy_ext_toast';
      toast.style.cssText = 'position:fixed;top:10px;right:10px;z-index:99999;background:#111;color:#0f0;padding:8px 16px;border-radius:4px;font:14px monospace;pointer-events:none;';
      document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.style.opacity = '1';
    clearTimeout(_toastTimer);
    _toastTimer = setTimeout(function() { toast.style.opacity = '0'; }, 3000);
  }

  // 判断是否目标博主
  function isTarget(author) {
    if (!TARGET_SECUID) return true; // 未设置目标 → 全部捕获
    if (!author) return true;        // 无作者信息 → 放行
    if (author.sec_uid && author.sec_uid !== TARGET_SECUID && author.nickname !== TARGET_NICKNAME) return false;
    return true;
  }

  function notify(awemeId, desc, mp3, author) {
    if (!mp3 || !awemeId) return;
    if (SEEN_MP3.has(mp3)) return;
    if (!isTarget(author)) {
      console.log('[DouyinExt] 跳过非目标: ' + (author && author.nickname));
      return;
    }
    SEEN_MP3.add(mp3);
    count++;
    window.postMessage({ type: '_DY_NEW', id: awemeId, title: desc || '', mp3: mp3 }, '*');
    var label = (desc || '').slice(0, 25) || awemeId;
    console.log('[DouyinExt] #' + count + ' ' + label);
    showToast('✅ #' + count + ' ' + label);
  }

  function extractFromJson(obj) {
    if (!obj || typeof obj !== 'object') return;
    function check(item) {
      if (!item || typeof item !== 'object') return;
      var author = item.author || {};
      var id = item.aweme_id || '';
      var desc = item.desc || '';
      var mp3 = (item.music && item.music.play_url && item.music.play_url.url_list && item.music.play_url.url_list[0]) || '';
      if (mp3) notify(id, desc, mp3, author);
    }
    if (obj.aweme_detail) check(obj.aweme_detail);
    if (Array.isArray(obj.aweme_list)) {
      for (var i = 0; i < obj.aweme_list.length; i++) check(obj.aweme_list[i]);
    }
  }

  // == fetch 拦截 ==
  var origFetch = window.fetch;
  window.fetch = function(input, init) {
    var url = typeof input === 'string' ? input : (input && input.url) || '';
    var p = origFetch.call(this, input, init);
    if (url.indexOf('/aweme/') !== -1 || url.indexOf('/web/aweme/') !== -1) {
      p.then(function(resp) {
        try {
          var clone = resp.clone();
          clone.text().then(function(text) {
            if (text && text.length > 100) {
              try { extractFromJson(JSON.parse(text)); } catch(e) {}
            }
          }).catch(function(){});
        } catch(e) {}
      }).catch(function(){});
    }
    return p;
  };

  // == XHR 拦截 ==
  var OrigXHR = window.XMLHttpRequest;
  window.XMLHttpRequest = function() {
    var xhr = new OrigXHR();
    var reqUrl = '';
    var origOpen = xhr.open;
    xhr.open = function(method, url) {
      reqUrl = (typeof url === 'string') ? url : '';
      return origOpen.apply(xhr, [].slice.call(arguments));
    };
    xhr.addEventListener('load', function() {
      if (reqUrl && (reqUrl.indexOf('/aweme/') !== -1 || reqUrl.indexOf('/web/aweme/') !== -1)) {
        try { var t = xhr.responseText; if (t && t.length > 100) { try { extractFromJson(JSON.parse(t)); } catch(e) {} } } catch(e) {}
      }
    });
    return xhr;
  };
  window.XMLHttpRequest.prototype = OrigXHR.prototype;

  // == iframe SSR 回退 ==
  function getModalId() { var m = location.search.match(/modal_id=(\d+)/); return m ? m[1] : ''; }

  function loadViaIframe(modalId) {
    if (!modalId) return;
    var iframe = document.createElement('iframe');
    iframe.style.cssText = 'position:fixed;left:-9999px;width:1px;height:1px;';
    iframe.src = location.pathname + '?modal_id=' + modalId;
    var resolved = false;
    iframe.onload = function() {
      var retries = 0;
      var check = setInterval(function() {
        retries++;
        try {
          var s = iframe.contentDocument.querySelector('script#RENDER_DATA');
          if (s) {
            var d = JSON.parse(decodeURIComponent(s.textContent));
            var vd = d.app && d.app.videoDetail;
            if (vd) {
              var au = vd.authorInfo || {};
              var mp3 = vd.music && vd.music.playUrl && vd.music.playUrl.urlList && vd.music.playUrl.urlList[0];
              if (mp3) notify(vd.awemeId, vd.desc, mp3, { sec_uid: au.secUid, nickname: au.nickname });
            }
            clearInterval(check); resolved = true; iframe.remove(); return;
          }
        } catch(e) {}
        if (retries > 15 && !resolved) { clearInterval(check); iframe.remove(); }
      }, 800);
    };
    document.body.appendChild(iframe);
    setTimeout(function() { if (iframe.parentNode && !resolved) iframe.remove(); }, 20000);
  }

  // 轮询 URL 变化
  setInterval(function() {
    var id = getModalId();
    if (id && id !== lastModalId) {
      lastModalId = id;
      setTimeout(function() { loadViaIframe(id); }, 1500);
    }
  }, 1000);

  // 初始
  setTimeout(function() { lastModalId = getModalId(); if (lastModalId) loadViaIframe(lastModalId); }, 3000);

  console.log('[DouyinExt v6] 目标: ' + (TARGET_SECUID || '全部') + ' | 自动检测');
})();
