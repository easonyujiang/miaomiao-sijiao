/**
 * 妙喵私教 — 沙盒入口桥接
 *
 * 在抖音/B站视频页注入「进入沙盘」按钮，并支持从沙盘页跳回原视频。
 */
(function () {
  'use strict';

  const SANDBOX_ORIGIN = 'http://localhost:3000';
  const DEFAULT_SANDBOX_ID = 'japan_lost_30_demo';

  function getVideoInfo() {
    const host = location.hostname;
    const isBilibili = host.includes('bilibili.com');
    const isDouyin = host.includes('douyin.com');

    let videoId = '';
    let title = document.title || '';

    if (isBilibili) {
      const match = location.pathname.match(/\/video\/(BV\w+)/);
      videoId = match ? match[1] : '';
      const h1 = document.querySelector('h1.video-title, h1.title');
      if (h1) title = h1.textContent.trim();
    } else if (isDouyin) {
      const match = location.pathname.match(/\/video\/(\d+)/);
      videoId = match ? match[1] : '';
    }

    return { platform: isBilibili ? 'bilibili' : isDouyin ? 'douyin' : 'unknown', videoId, title };
  }

  function getVideoElement() {
    return document.querySelector('video');
  }

  function seekVideo(seconds) {
    const video = getVideoElement();
    if (!video) return false;
    video.currentTime = seconds;
    try {
      video.play();
    } catch (_) {}
    return true;
  }

  function createSandboxButton() {
    if (document.getElementById('miao-sandbox-entry')) return;

    const btn = document.createElement('button');
    btn.id = 'miao-sandbox-entry';
    btn.textContent = '🎮 进入沙盘';
    btn.style.cssText = `
      position: fixed;
      right: 16px;
      bottom: 120px;
      z-index: 999999;
      padding: 10px 16px;
      border-radius: 999px;
      border: none;
      background: linear-gradient(135deg, #6366f1, #8b5cf6);
      color: #fff;
      font-size: 14px;
      font-weight: 600;
      box-shadow: 0 4px 14px rgba(99, 102, 241, 0.4);
      cursor: pointer;
      transition: transform 0.15s ease;
    `;
    btn.addEventListener('mouseenter', () => (btn.style.transform = 'scale(1.05)'));
    btn.addEventListener('mouseleave', () => (btn.style.transform = 'scale(1)'));

    btn.addEventListener('click', () => {
      const info = getVideoInfo();
      const params = new URLSearchParams({
        platform: info.platform,
        videoId: info.videoId,
        title: encodeURIComponent(info.title),
      });
      const url = `${SANDBOX_ORIGIN}/sandbox/${DEFAULT_SANDBOX_ID}/?${params.toString()}`;
      window.open(url, '_blank');
    });

    document.body.appendChild(btn);
  }

  // 监听来自 background / sandbox 页的跳转请求
  if (typeof chrome !== 'undefined' && chrome.runtime && chrome.runtime.onMessage) {
    chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
      if (msg.type === 'SEEK_VIDEO') {
        const ok = seekVideo(msg.seconds || 0);
        sendResponse({ ok });
      }
      if (msg.type === 'PING') {
        sendResponse({ ok: true, platform: getVideoInfo().platform });
      }
      return true;
    });
  }

  // 暴露全局桥接对象，供同页打开的沙盘页使用
  window.miaoSandboxBridge = {
    seekVideo: (ms) => seekVideo((ms || 0) / 1000),
    getVideoInfo,
  };

  // 延迟注入按钮，等待页面视频元素稳定
  function init() {
    if (!getVideoElement()) {
      setTimeout(init, 1000);
      return;
    }
    createSandboxButton();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
