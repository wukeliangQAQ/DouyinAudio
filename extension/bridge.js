// bridge.js v3 - 暂停/恢复 + 白名单
(function() {
  'use strict';

  var videos = [];
  var targetSecUid = '';
  var targetNickname = '';
  var paused = false;
  var whitelist = [];

  // 自动检测当前页面博主
  function detectTarget() {
    var m = location.pathname.match(/\/user\/(MS4wLj[A-Za-z0-9_=-]+)/);
    return { secUid: m ? m[1] : '', nickname: '' };
  }

  chrome.storage.local.get(['videos', 'seenMp3', 'target', 'paused', 'whitelist'], function(data) {
    videos = data.videos || [];
    paused = data.paused || false;
    whitelist = data.whitelist || [];
    if (data.target) {
      targetSecUid = data.target.secUid || '';
      targetNickname = data.target.nickname || '';
    } else {
      var dt = detectTarget();
      targetSecUid = dt.secUid;
      targetNickname = dt.nickname;
    }
    syncAll();
    render();
  });

  window.addEventListener('message', function(event) {
    if (event.source !== window) return;
    if (!event.data) return;
    if (event.data.type === '_DY_NEW' && !paused) {
      var item = { id: event.data.id, title: event.data.title, mp3: event.data.mp3 };
      if (videos.some(function(v) { return v.mp3 === item.mp3; })) return;
      videos.push(item);
      save();
      render();
    }
    // 接收 MAIN 世界发来的作者信息（用于白名单）
    if (event.data.type === '_DY_AUTHOR' && event.data.nickname) {
      updateWhitelist(event.data.secUid, event.data.nickname);
    }
  });

  function updateWhitelist(secUid, nickname) {
    if (!secUid || !nickname) return;
    var exists = whitelist.some(function(w) { return w.secUid === secUid; });
    if (!exists) {
      whitelist.unshift({ secUid: secUid, nickname: nickname });
      if (whitelist.length > 20) whitelist = whitelist.slice(0, 20);
      save();
      render();
    }
  }

  function save() {
    chrome.storage.local.set({
      videos: videos,
      seenMp3: videos.map(function(v) { return v.mp3; }),
      target: { secUid: targetSecUid, nickname: targetNickname },
      paused: paused,
      whitelist: whitelist
    });
  }

  function syncAll() {
    window.postMessage({ type: '_DY_SET_TARGET', secUid: targetSecUid, nickname: targetNickname }, '*');
    window.postMessage({ type: '_DY_PAUSE', paused: paused }, '*');
    window.postMessage({ type: '_DY_SEEN_INIT', urls: videos.map(function(v) { return v.mp3; }) }, '*');
  }

  function togglePause() {
    paused = !paused;
    save();
    syncAll();
    render();
  }

  function setTarget(secUid, nickname) {
    targetSecUid = secUid || '';
    targetNickname = nickname || '';
    if (!targetSecUid) {
      var dt = detectTarget();
      targetSecUid = dt.secUid;
      targetNickname = dt.nickname;
    }
    save();
    syncAll();
    render();
  }

  // == 浮窗面板 ==
  var panel = null;
  var collapsed = false;

  function createPanel() {
    if (panel) return;
    panel = document.createElement('div');
    panel.id = '_dy_ext_panel';

    var label = targetNickname || targetSecUid || '全部博主';
    if (label.length > 12) label = label.slice(0, 12) + '..';

    panel.innerHTML =
      // 标题栏
      '<div id="_dy_ext_header" style="background:#00ff88;color:#111;padding:6px 10px;cursor:pointer;font:bold 13px monospace;display:flex;justify-content:space-between;align-items:center">' +
        '<span style="display:flex;align-items:center;gap:6px">' +
          '<button id="_dy_ext_pause" style="border:none;background:#333;color:#0f0;font:12px monospace;cursor:pointer;border-radius:3px;padding:2px 6px;min-width:28px">' + (paused ? '▶' : '⏸') + '</button>' +
          '<span>🎵 <span id="_dy_ext_label">' + escapeHtml(label) + '</span> (<span id="_dy_ext_count">0</span>)</span>' +
        '</span>' +
        '<span style="display:flex;gap:4px;align-items:center">' +
          '<button id="_dy_ext_auto" style="border:none;background:#333;color:#0f0;font:10px monospace;cursor:pointer;border-radius:3px;padding:2px 6px" title="自动检测当前页">🔄</button>' +
          '<span id="_dy_ext_toggle" style="cursor:pointer">_</span>' +
        '</span>' +
      '</div>' +
      // 主体
      '<div id="_dy_ext_body" style="max-height:350px;overflow-y:auto;padding:6px">' +
        // 目标输入行
        '<div id="_dy_ext_target_row" style="display:flex;gap:4px;margin-bottom:6px">' +
          '<input id="_dy_ext_input" placeholder="secUid / 昵称" style="flex:1;padding:3px 6px;border:1px solid #333;border-radius:3px;background:#111;color:#eee;font:11px monospace">' +
          '<button id="_dy_ext_set" style="border:none;background:#00ff88;color:#111;font:10px monospace;cursor:pointer;border-radius:3px;padding:2px 8px">设置</button>' +
          '<button id="_dy_ext_addwl" style="border:none;background:#333;color:#0f0;font:10px monospace;cursor:pointer;border-radius:3px;padding:2px 6px" title="加入白名单">⭐</button>' +
        '</div>' +
        // 白名单
        '<div id="_dy_ext_whitelist" style="margin-bottom:6px"></div>' +
        // 列表
        '<div id="_dy_ext_list"></div>' +
        // 按钮栏
        '<div style="position:sticky;bottom:0;background:#1a1a2e;padding:6px 0;display:flex;gap:4px;flex-wrap:wrap">' +
          '<button id="_dy_ext_dl" style="flex:1;padding:4px;border:none;background:#00ff88;color:#111;font:11px monospace;cursor:pointer;border-radius:3px">⬇ JSON</button>' +
          '<button id="_dy_ext_copy" style="flex:1;padding:4px;border:none;background:#333;color:#0f0;font:11px monospace;cursor:pointer;border-radius:3px">📋 复制</button>' +
          '<button id="_dy_ext_clear" style="flex:1;padding:4px;border:none;background:#444;color:#aaa;font:11px monospace;cursor:pointer;border-radius:3px">🗑 清空</button>' +
        '</div>' +
      '</div>';
    panel.style.cssText = 'position:fixed;bottom:10px;right:10px;z-index:99999;width:320px;background:#1a1a2e;color:#eee;border-radius:6px;overflow:hidden;font:12px monospace;box-shadow:0 0 20px rgba(0,255,136,0.3);border:1px solid #333';
    document.body.appendChild(panel);

    // 事件绑定
    document.getElementById('_dy_ext_toggle').addEventListener('click', function() {
      collapsed = !collapsed;
      document.getElementById('_dy_ext_body').style.display = collapsed ? 'none' : 'block';
      this.textContent = collapsed ? '□' : '_';
    });

    document.getElementById('_dy_ext_pause').addEventListener('click', togglePause);

    document.getElementById('_dy_ext_auto').addEventListener('click', function() {
      setTarget('', '');
      document.getElementById('_dy_ext_input').value = '';
    });

    document.getElementById('_dy_ext_set').addEventListener('click', function() {
      var val = document.getElementById('_dy_ext_input').value.trim();
      setTarget(val, val ? '' : '');
    });

    document.getElementById('_dy_ext_addwl').addEventListener('click', function() {
      var val = document.getElementById('_dy_ext_input').value.trim() || targetSecUid;
      if (val) updateWhitelist(val, targetNickname || val);
    });

    document.getElementById('_dy_ext_input').addEventListener('keydown', function(e) {
      if (e.key === 'Enter') document.getElementById('_dy_ext_set').click();
    });

    document.getElementById('_dy_ext_input').value = targetSecUid || '';

    // 下载
    document.getElementById('_dy_ext_dl').addEventListener('click', function() {
      var blob = new Blob([JSON.stringify(videos, null, 2)], { type: 'application/json' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'douyin_audio_' + videos.length + '.json';
      a.click();
    });

    // 复制
    document.getElementById('_dy_ext_copy').addEventListener('click', function() {
      navigator.clipboard.writeText(JSON.stringify(videos, null, 2)).then(function() {
        alert('已复制 ' + videos.length + ' 条');
      });
    });

    // 清空
    document.getElementById('_dy_ext_clear').addEventListener('click', function() {
      if (confirm('清空全部 ' + videos.length + ' 条？')) {
        videos = [];
        save();
        syncAll();
        render();
      }
    });
  }

  function render() {
    if (!panel) createPanel();
    if (!panel) return; // 安全检查

    // 暂停按钮
    var pauseBtn = document.getElementById('_dy_ext_pause');
    if (pauseBtn) {
      pauseBtn.textContent = paused ? '▶' : '⏸';
      pauseBtn.style.color = paused ? '#ff0' : '#0f0';
    }

    // 标签
    var label = targetNickname || targetSecUid || '全部';
    if (label.length > 12) label = label.slice(0, 12) + '..';
    var lblEl = document.getElementById('_dy_ext_label');
    if (lblEl) lblEl.textContent = label;
    var cntEl = document.getElementById('_dy_ext_count');
    if (cntEl) cntEl.textContent = videos.length;

    // 白名单
    var wlEl = document.getElementById('_dy_ext_whitelist');
    if (wlEl) {
      if (whitelist.length === 0) {
        wlEl.innerHTML = '';
      } else {
      wlEl.innerHTML = '<div style="font-size:10px;color:#888;margin-bottom:2px">⭐ 白名单:</div>' +
        whitelist.slice(0, 8).map(function(w) {
        var nm = w.nickname || w.secUid;
        if (nm.length > 8) nm = nm.slice(0, 8);
        var active = (w.secUid === targetSecUid) ? 'border:1px solid #0f0;' : 'border:1px solid #333;';
        return '<button class="_dy_wl_btn" data-sid="' + escapeHtml(w.secUid) + '" style="' + active + 'background:#16213e;color:#eee;font:10px monospace;cursor:pointer;border-radius:3px;padding:2px 5px;margin:1px">' + escapeHtml(nm) + '</button>';
      }).join('');
      // 绑定白名单点击
      setTimeout(function() {
        var btns = document.querySelectorAll('._dy_wl_btn');
        btns.forEach(function(b) {
          b.addEventListener('click', function() {
            var sid = this.dataset.sid;
            var w = whitelist.find(function(x) { return x.secUid === sid; });
            if (w) setTarget(w.secUid, w.nickname);
          });
        });
      }, 100);
      }
    }

    // 列表
    var list = document.getElementById('_dy_ext_list');
    if (!list) return;
    if (videos.length === 0) {
      list.innerHTML = paused
        ? '<div style="color:#ff0;text-align:center;padding:20px">⏸ 已暂停捕获</div>'
        : '<div style="color:#666;text-align:center;padding:20px">浏览视频自动捕获</div>';
    } else {
      list.innerHTML = videos.slice().reverse().map(function(v, i) {
        var n = videos.length - i;
        return '<div style="background:#16213e;border-radius:3px;padding:4px 6px;margin-bottom:4px">' +
          '<span style="color:#0f0">#' + n + '</span> ' +
          '<span style="color:#fff">' + escapeHtml((v.title || '').slice(0, 40)) + '</span>' +
          '<div style="color:#888;font-size:10px;word-break:break-all">' + escapeHtml(v.mp3.slice(0, 55)) + '...</div>' +
        '</div>';
      }).join('');
    }
  }

  function escapeHtml(s) {
    var d = document.createElement('div'); d.textContent = s; return d.innerHTML;
  }

  if (document.body) { createPanel(); render(); }
  else { document.addEventListener('DOMContentLoaded', function() { createPanel(); render(); }); }

  console.log('[DouyinExt BRIDGE v3] 暂停/白名单就绪');
})();
