/* 网站交互目录：01 手机导航；02 卡片视频；03 首页分类；04 图片大图；05 简历打印。 */
"use strict";
document.documentElement.classList.add("js");

// 01 手机导航：窄屏展开，Escape 关闭。
const menuButton = document.querySelector(".menu-toggle");
const menu = document.querySelector(".site-nav");
menuButton?.addEventListener("click", () => {
  const open = menuButton.getAttribute("aria-expanded") !== "true";
  menuButton.setAttribute("aria-expanded", String(open));
  menu.classList.toggle("is-open", open);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menu?.classList.contains("is-open")) {
    menu.classList.remove("is-open");
    menuButton.setAttribute("aria-expanded", "false");
    menuButton.focus();
  }
});

// 02 卡片视频：5 秒源文件自带 loop，进入视口才加载；封面不依赖视频成功。
// 先收集全部卡片，再运行分类，保证切换分类后恢复的卡片也能播放。
const cardPreviews = (() => {
  const videos = [...document.querySelectorAll(".entry-video[data-preview-src]")];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const connection = navigator.connection;
  const states = new Map(videos.map(video => [video, { visible: false, failed: false, attempt: 0 }]));
  const allowed = () => !reducedMotion.matches && !connection?.saveData && !document.hidden;

  function visiblePart(video) {
    if (!video.isConnected) return false;
    const rect = video.getBoundingClientRect();
    if (!rect.width || !rect.height) return false;
    const width = Math.max(0, Math.min(rect.right, innerWidth) - Math.max(rect.left, 0));
    const height = Math.max(0, Math.min(rect.bottom, innerHeight) - Math.max(rect.top, 0));
    return width * height / (rect.width * rect.height) >= .15;
  }

  function stop(video) {
    states.get(video).attempt++;
    video.pause();
    video.closest(".entry-media").classList.remove("is-playing");
  }

  function update(video, visible) {
    const state = states.get(video);
    state.visible = visible;
    if (!visible || !allowed() || state.failed) {
      stop(video);
      return;
    }
    // 失败、慢网与自动播放被拒绝时不隐藏 img，也不暴露空播放器。
    if (!video.getAttribute("src")) {
      video.muted = true;
      video.defaultMuted = true;
      video.src = video.dataset.previewSrc;
      video.load();
    }
    if (!video.paused) return;
    const attempt = ++state.attempt;
    video.play()?.catch(() => {
      if (state.attempt === attempt) video.closest(".entry-media").classList.remove("is-playing");
    });
  }

  function refresh() {
    videos.forEach(video => update(video, visiblePart(video)));
  }

  videos.forEach(video => {
    const media = video.closest(".entry-media");
    video.addEventListener("playing", () => {
      const reveal = () => {
        if (allowed() && states.get(video).visible && video.isConnected && !video.paused && video.readyState >= 2) media.classList.add("is-playing");
      };
      if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(reveal);
      else requestAnimationFrame(reveal);
    });
    ["waiting", "pause"].forEach(event => video.addEventListener(event, () => media.classList.remove("is-playing")));
    video.addEventListener("stalled", () => {
      if (video.readyState < 3) media.classList.remove("is-playing");
    });
    video.addEventListener("error", () => {
      states.get(video).failed = true;
      stop(video);
    });
  });

  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => entries.forEach(entry => update(entry.target, entry.isIntersecting && entry.intersectionRatio >= .15)), { threshold: [0, .15] });
    videos.forEach(video => observer.observe(video));
  } else {
    let scheduled = false;
    const schedule = () => {
      if (!scheduled) requestAnimationFrame(() => { scheduled = false; refresh(); });
      scheduled = true;
    };
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
  }
  document.addEventListener("visibilitychange", refresh);
  reducedMotion.addEventListener("change", refresh);
  connection?.addEventListener?.("change", refresh);
  window.addEventListener("pagehide", () => videos.forEach(stop));
  window.addEventListener("pageshow", refresh);
  return { refresh };
})();

// 03 首页连续作品与分类：只读取生成页面上的 data-*，不在 JS 中存作品文案。
const gallery = document.querySelector("#portfolio");
if (gallery) {
  const cards = [...gallery.querySelectorAll(".work-entry")];
  const filters = [...document.querySelectorAll("[data-filter]")];
  let selected = "all";

  function arrange() {
    const categoryCards = cards.filter(card => selected === "all"
      ? card.dataset.categoryOnly !== "true"
      : card.dataset.categories.split(" ").includes(selected));
    const visible = categoryCards;
    gallery.replaceChildren(...visible);
    cardPreviews.refresh();
    filters.forEach(filter => {
      if (filter.dataset.filter === selected) filter.setAttribute("aria-current", "true");
      else filter.removeAttribute("aria-current");
    });
    const name = filters.find(filter => filter.dataset.filter === selected)?.textContent ?? "全部作品";
    document.querySelector("#filter-status").textContent = `${name} / ${visible.length} 项`;
  }

  function readCategory() {
    const requested = new URLSearchParams(location.hash.slice(1)).get("category");
    selected = filters.some(filter => filter.dataset.filter === requested) ? requested : "all";
    arrange();
  }

  filters.forEach(filter => filter.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    const category = filter.dataset.filter;
    if (category !== selected) {
      history.pushState(null, "", category === "all" ? location.pathname + location.search : `#category=${category}`);
      selected = category;
      arrange();
    }
  }));
  window.addEventListener("popstate", readCategory);
  window.addEventListener("hashchange", readCategory);
  readCategory();
}

// 04 项目图片大图：图片来自 media 配置；视频保留浏览器原生播放控制。
const dialog = document.querySelector(".lightbox");
const pictures = [...document.querySelectorAll("[data-lightbox]")];
if (dialog && typeof dialog.showModal === "function") {
  let index = 0;
  let trigger;
  const image = dialog.querySelector(".lightbox-image");
  const caption = dialog.querySelector(".lightbox-caption");
  const previous = dialog.querySelector(".lightbox-prev");
  const next = dialog.querySelector(".lightbox-next");

  function showPicture(position) {
    index = Math.max(0, Math.min(position, pictures.length - 1));
    image.src = pictures[index].href;
    image.alt = pictures[index].dataset.caption;
    caption.textContent = image.alt;
    previous.disabled = index === 0;
    next.disabled = index === pictures.length - 1;
    dialog.querySelector(".lightbox-count").textContent = `${index + 1} / ${pictures.length}`;
  }

  pictures.forEach((picture, position) => picture.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    trigger = picture;
    showPicture(position);
    dialog.showModal();
    document.body.classList.add("has-lightbox");
  }));
  previous.addEventListener("click", () => showPicture(index - 1));
  next.addEventListener("click", () => showPicture(index + 1));
  dialog.querySelector(".lightbox-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft") { event.preventDefault(); showPicture(index - 1); }
    if (event.key === "ArrowRight") { event.preventDefault(); showPicture(index + 1); }
  });
  dialog.addEventListener("close", () => {
    document.body.classList.remove("has-lightbox");
    trigger?.focus();
  });
}

// 05 简历打印：正文来自 contents/resume.html。
document.querySelector(".print-button")?.addEventListener("click", () => window.print());
