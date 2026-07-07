// Popup JS for Douyin Audio Extractor

const listEl = document.getElementById('list');
const countEl = document.getElementById('count');
const statusEl = document.getElementById('status');

function render() {
  chrome.storage.local.get(['videos'], (data) => {
    const videos = data.videos || [];
    countEl.textContent = `已捕获: ${videos.length} 条`;
    
    if (videos.length === 0) {
      listEl.innerHTML = '<div style="color:#666;text-align:center;padding:20px">去抖音点开视频即可自动捕获<br>MP3 链接</div>';
      return;
    }

    listEl.innerHTML = videos.slice().reverse().map((v, i) => `
      <div class="item">
        <div class="id">#${videos.length - i} ID:${v.id}</div>
        <div class="title">${escapeHtml(v.title || '(无标题)')}</div>
        <div class="mp3">${escapeHtml(v.mp3.slice(0, 80))}...</div>
      </div>
    `).join('');
  });
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function status(msg) {
  statusEl.textContent = msg;
  setTimeout(() => { statusEl.textContent = ''; }, 2000);
}

document.getElementById('download').addEventListener('click', () => {
  chrome.storage.local.get(['videos'], (data) => {
    const videos = data.videos || [];
    if (videos.length === 0) {
      status('没有数据可下载');
      return;
    }
    const blob = new Blob([JSON.stringify(videos, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `douyin_audio_${videos.length}.json`;
    a.click();
    URL.revokeObjectURL(url);
    status(`已下载 ${videos.length} 条`);
  });
});

document.getElementById('copy').addEventListener('click', () => {
  chrome.storage.local.get(['videos'], (data) => {
    const videos = data.videos || [];
    if (videos.length === 0) {
      status('没有数据可复制');
      return;
    }
    navigator.clipboard.writeText(JSON.stringify(videos, null, 2)).then(() => {
      status(`已复制 ${videos.length} 条到剪贴板`);
    });
  });
});

document.getElementById('clear').addEventListener('click', () => {
  chrome.storage.local.set({ videos: [], seenMp3: [] }, () => {
    status('已清空');
    render();
  });
});

render();
