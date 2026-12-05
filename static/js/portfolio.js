/* 网站交互目录：01 手机导航；02 首页分类/更多作品；03 图片大图；04 简历打印；05 邮件表单。 */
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

// 02 首页分类与更多作品：只读取生成页面上的 data-*，不在 JS 中存作品文案。
const gallery = document.querySelector("#portfolio");
if (gallery) {
  const cards = [...gallery.querySelectorAll(".work-entry")];
  const filters = [...document.querySelectorAll("[data-filter]")];
  const more = document.querySelector(".load-more");
  let selected = "all";
  let expanded = false;

  function arrange() {
    const categoryCards = cards.filter(card => selected === "all"
      ? card.dataset.categoryOnly !== "true"
      : card.dataset.categories.split(" ").includes(selected));
    const visible = selected === "all" && !expanded
      ? categoryCards.filter(card => card.dataset.selected === "true")
      : categoryCards;
    gallery.replaceChildren(...visible);
    filters.forEach(filter => {
      if (filter.dataset.filter === selected) filter.setAttribute("aria-current", "true");
      else filter.removeAttribute("aria-current");
    });
    more.hidden = selected !== "all" || categoryCards.length <= visible.length && !expanded;
    more.textContent = expanded ? more.dataset.less + " ↑" : more.dataset.more + " ↓";
    more.setAttribute("aria-expanded", String(expanded));
    const name = filters.find(filter => filter.dataset.filter === selected)?.textContent ?? "全部作品";
    document.querySelector("#filter-status").textContent = `${name} / ${visible.length} 项`;
  }

  function readCategory() {
    const requested = new URLSearchParams(location.hash.slice(1)).get("category");
    selected = filters.some(filter => filter.dataset.filter === requested) ? requested : "all";
    expanded = false;
    arrange();
  }

  filters.forEach(filter => filter.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    const category = filter.dataset.filter;
    if (category !== selected) {
      history.pushState(null, "", category === "all" ? location.pathname + location.search : `#category=${category}`);
      selected = category;
      expanded = false;
      arrange();
    }
  }));
  more.addEventListener("click", () => {
    expanded = !expanded;
    arrange();
    if (!expanded) more.scrollIntoView({block: "center", behavior: "auto"});
  });
  window.addEventListener("popstate", readCategory);
  window.addEventListener("hashchange", readCategory);
  readCategory();
}

// 03 项目图片大图：图片来自 media 配置；视频保留浏览器原生播放控制。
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

// 04 简历打印：正文来自 contents/resume.html。
document.querySelector(".print-button")?.addEventListener("click", () => window.print());

// 05 联系表单：收件地址来自 site.json，经 data-recipient 注入。
const contactForm = document.querySelector(".contact-form");
contactForm?.addEventListener("submit", event => {
  event.preventDefault();
  if (!contactForm.reportValidity()) return;
  const values = new FormData(contactForm);
  const subject = `作品集联系 · ${values.get("name").trim()}`;
  const body = `姓名：${values.get("name").trim()}\n联系邮箱：${values.get("email").trim()}\n\n${values.get("message").trim()}`;
  window.location.href = `mailto:${contactForm.dataset.recipient}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
});
