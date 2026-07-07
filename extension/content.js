// == Douyin Audio Extractor v3 ==
// 注入到页面主世界，拦截真实的 fetch/XHR 提取 MP3 URL

const MAIN_WORLD_SCRIPT = function() {
  'use strict';

  const SEEN_MP3 = new Set();
  let COLLECTED = [];
  let toastTimer = null;

  function showToast(msg) {
    let toast = document.getElementById('_dy_ext_toast');
    if (!toast) {
      toast = document.createElement('div');
      toast.id = '_dy_ext_toast';
      toast.style.cssText = 'position:fixed;top:10px;right:10px;z-index:99999;background:#111;color:#0f0;padding:8px 16px;border-radius:4px;font:14px monospace;pointer-events:none;transition:opacity 0.3s';
      document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.style.opacity = '1';
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.style.opacity = '0'; }, 2500);
  }

  function tryAdd(awemeId, desc, mp3) {
    if (!mp3 || !awemeId) return false;
    if (SEEN_MP3.has(mp3)) return false;
    SEEN_MP3.add(mp3);
    const item = { id: awemeId, title: desc || '', mp3 };
    COLLECTED.push(item);
    
    // 通过 postMessage 发送给扩展的 content script 存储
    window.postMessage({ type: '_DY_EXT_NEW', data: item }, '*');
    window.postMessage({ type: '_DY_EXT_SEEN', data: mp3 }, '*');
    
    showToast(`✅ #${COLLECTED.length} ${(desc||'').slice(0, 20) || awemeId}`);
    return true;
  }

  function extractFromJson(obj) {
    if (!obj || typeof obj !== 'object') return;
    
    // aweme_detail (单个视频)
    const detail = obj.aweme_detail;
    if (detail) {
      tryAdd(detail.aweme_id || '', detail.desc || '', detail.music?.play_url?.url_list?.[0]);
    }
    
    // aweme_list (列表)
    if (Array.isArray(obj.aweme_list)) {
      obj.aweme_list.forEach(item => {
        tryAdd(item.aweme_id || '', item.desc || '', item.music?.play_url?.url_list?.[0]);
      });
    }

    // 递归查找嵌套的 aweme_detail
    if (!detail) {
      for (const key of Object.keys(obj)) {
        const val = obj[key];
        if (val && typeof val === 'object') {
          if (val.aweme_detail || (Array.isArray(val.aweme_list) && val.aweme_list.length > 0)) {
            extractFromJson(val);
          }
        }
      }
    }
  }

  // == 拦截 fetch ==
  const origFetch = window.fetch;
  window.fetch = async function(...args) {
    const resp = await origFetch.apply(this, args);
    try {
      const url = (typeof args[0] === 'string' ? args[0] : args[0]?.url) || '';
      if (url.includes('/aweme/') || url.includes('/web/aweme/')) {
        const clone = resp.clone();
        clone.text().then(text => {
          if (text && text.length > 100) {
            try { extractFromJson(JSON.parse(text)); } catch(e) {}
          }
        }).catch(() => {});
      }
    } catch(e) {}
    return resp;
  };

  // == 拦截 XMLHttpRequest ==
  const OrigXHR = window.XMLHttpRequest;
  window.XMLHttpRequest = function() {
    const xhr = new OrigXHR();
    const origOpen = xhr.open;
    let reqUrl = '';

    xhr.open = function(method, url, ...rest) {
      reqUrl = typeof url === 'string' ? url : '';
      return origOpen.call(this, method, url, ...rest);
    };

    xhr.addEventListener('load', function() {
      if (reqUrl && (reqUrl.includes('/aweme/') || reqUrl.includes('/web/aweme/'))) {
        try {
          const text = xhr.responseText;
          if (text && text.length > 100) {
            try { extractFromJson(JSON.parse(text)); } catch(e) {}
          }
        } catch(e) {}
      }
    });

    return xhr;
  };
  window.XMLHttpRequest.prototype = OrigXHR.prototype;

  // == 首次加载：尝试 RENDER_DATA ==
  setTimeout(() => {
    const script = document.querySelector('script#RENDER_DATA');
    if (script) {
      try {
        const data = JSON.parse(decodeURIComponent(script.textContent));
        const vd = data.app?.videoDetail;
        if (vd) tryAdd(vd.awemeId, vd.desc, vd.music?.playUrl?.urlList?.[0]);
        const list = data.app?.preloadAwemeList;
        if (Array.isArray(list)) {
          list.forEach(item => tryAdd(item.aweme_id, item.desc, item.music?.play_url?.url_list?.[0]));
        }
      } catch(e) {}
    }
  }, 2000);

  // == 接收扩展传来的已有数据来初始化去重 ==
  window.addEventListener('message', (e) => {
    if (e.data?.type === '_DY_EXT_INIT') {
      if (e.data.seenMp3) e.data.seenMp3.forEach(url => SEEN_MP3.add(url));
      if (e.data.videos) {
        COLLECTED = e.data.videos;
        COLLECTED.forEach(v => { if (v.mp3) SEEN_MP3.add(v.mp3); });
      }
    }
  });

  console.log('[Douyin Audio Extractor v3 MAIN] 已注入 - 拦截 fetch/XHR');
};

// == Content script: 注入到页面主世界 ==
const script = document.createElement('script');
script.textContent = '(' + MAIN_WORLD_SCRIPT.toString() + ')()';
(document.head || document.documentElement).appendChild(script);
script.remove();

// == Content script: 中转消息到 storage ==
window.addEventListener('message', (event) => {
  if (event.source !== window) return;
  
  if (event.data?.type === '_DY_EXT_NEW') {
    chrome.storage.local.get(['videos'], (data) => {
      const videos = data.videos || [];
      videos.push(event.data.data);
      chrome.storage.local.set({ videos });
    });
  }
  
  if (event.data?.type === '_DY_EXT_SEEN') {
    chrome.storage.local.get(['seenMp3'], (data) => {
      const seen = data.seenMp3 || [];
      if (!seen.includes(event.data.data)) {
        seen.push(event.data.data);
        chrome.storage.local.set({ seenMp3: seen });
      }
    });
  }
});

// == 给主世界注入已有数据 ==
chrome.storage.local.get(['videos', 'seenMp3'], (data) => {
  window.postMessage({ type: '_DY_EXT_INIT', videos: data.videos || [], seenMp3: data.seenMp3 || [] }, '*');
});
