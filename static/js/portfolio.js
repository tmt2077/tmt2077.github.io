/* Progressive enhancement; the portfolio and every project remain readable without JS. */
"use strict";
document.documentElement.classList.add("js");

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

const gallery = document.querySelector("#portfolio");
if (gallery) {
  const cards = [...gallery.querySelectorAll(".work-card")];
  const filters = [...document.querySelectorAll("[data-filter]")];
  let selected = "all";
  let frame;

  function arrange() {
    const columns = window.innerWidth >= 1200 ? 5 : window.innerWidth >= 760 ? 3 : 2;
    const visible = cards.filter(card => selected === "all" || card.dataset.categories.split(" ").includes(selected));
    const content = document.createDocumentFragment();
    let index = 0;
    while (index < visible.length) {
      const featured = visible[index].classList.contains("work-card--featured");
      const count = featured ? columns - 1 : columns;
      const group = visible.slice(index, index + count);
      const row = document.createElement("div");
      row.className = "gallery-row";
      group.forEach(card => row.append(card));
      if (!featured && group.length < columns) {
        const spacer = document.createElement("span");
        spacer.className = "gallery-spacer";
        spacer.style.flexGrow = columns - group.length;
        spacer.setAttribute("aria-hidden", "true");
        row.append(spacer);
      }
      content.append(row);
      index += count;
    }
    gallery.replaceChildren(content);
    filters.forEach(filter => {
      if (filter.dataset.filter === selected) filter.setAttribute("aria-current", "true");
      else filter.removeAttribute("aria-current");
    });
    const name = filters.find(filter => filter.dataset.filter === selected)?.textContent ?? "全部作品";
    document.querySelector("#filter-status").textContent = `${name}，${visible.length} 项`;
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
  window.addEventListener("resize", () => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(arrange);
  });
  readCategory();
}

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

document.querySelector(".print-button")?.addEventListener("click", () => window.print());

const contactForm = document.querySelector(".contact-form");
contactForm?.addEventListener("submit", event => {
  event.preventDefault();
  if (!contactForm.reportValidity()) return;
  const values = new FormData(contactForm);
  const subject = `作品集联系 · ${values.get("name").trim()}`;
  const body = `姓名：${values.get("name").trim()}\n联系邮箱：${values.get("email").trim()}\n\n${values.get("message").trim()}`;
  window.location.href = `mailto:1613552846@qq.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
});
