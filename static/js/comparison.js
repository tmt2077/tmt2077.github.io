"use strict";

document.querySelectorAll(".comparison").forEach(setupComparison);

function setupComparison(figure) {
  const stage = figure.querySelector(".compare-stage");
  const range = stage.querySelector(".compare-range");
  const images = [...stage.querySelectorAll("img")];
  const selectors = [...figure.querySelectorAll("select")];
  const strip = figure.querySelector(".compare-views");
  const views = [...strip.querySelectorAll("a")];
  const title = figure.querySelector("h2").textContent;
  const caption = figure.querySelector(".compare-view");
  const status = figure.querySelector(".compare-status");
  const zoom = figure.querySelector(".compare-zoom");
  const full = figure.querySelector(".compare-full");
  const native = new Set((figure.dataset.native || "").split(" "));
  const group = figure.dataset.sync;
  const detailText = figure.querySelector(".compare-detail");
  const counts = new Map(views.filter(v => v.dataset.triangles)
    .map(v => [v, JSON.parse(v.dataset.triangles)]));
  const quads = new Map(views.filter(v => v.dataset.quads)
    .map(v => [v, JSON.parse(v.dataset.quads)]));
  const number = new Intl.NumberFormat("en-US");
  const clamp = (v, limit) => Math.min(limit, Math.max(-limit, v));
  let current = strip.querySelector("[aria-current]");
  let models = selectors.map(select => select.value);
  let scale = 1, x = 0, y = 0, drag, request = 0;
  let selected = current;

  function reveal(view) {
    const rect = view.getBoundingClientRect();
    const row = strip.getBoundingClientRect();
    if (rect.left < row.left || rect.right > row.right) {
      strip.scrollLeft += rect.left - row.left - (row.width - rect.width) / 2;
    }
  }

  function split(value) {
    range.value = value;
    stage.style.setProperty("--split", range.value + "%");
    range.setAttribute("aria-valuetext", "左图 " + Math.round(range.valueAsNumber) + "%");
  }
  range.addEventListener("input", () => split(range.value));
  range.addEventListener("keydown", e => {
    if (["ArrowLeft", "ArrowDown", "ArrowRight", "ArrowUp"].includes(e.key)) {
      e.preventDefault();
      const step = e.shiftKey ? 10 : 1;
      split(range.valueAsNumber + (["ArrowLeft", "ArrowDown"].includes(e.key) ? -step : step));
    }
  });

  // 同步移动两侧图片，始终在屏幕坐标系裁切分隔线。
  function transform(dx, dy) {
    x = clamp(dx, (scale - 1) / 2);
    y = clamp(dy, (scale - 1) / 2);
    stage.style.setProperty("--x", (100 * x) + "%");
    stage.style.setProperty("--y", (100 * y) + "%");
    stage.style.setProperty("--scale", scale);
    figure.classList.toggle("is-zoomed", scale > 1);
    zoom.setAttribute("aria-pressed", String(scale > 1));
    zoom.querySelector("span").textContent = scale > 1 ? "复位" : "放大";
  }

  // 等两侧图片都解码完成再一起更新，慢网下连续切换也不会混用机位。
  async function render() {
    const id = ++request;
    const view = selected;
    const next = selectors.map(select => select.value);
    const labels = selectors.map(select => select.selectedOptions[0].textContent);
    const detail = scale > 1 || figure.classList.contains("is-full");
    const sources = next.map(key => figure.dataset.folder + "/" + view.dataset.view + "-" + key + (detail && !native.has(key) ? "-4k" : "") + ".webp" + view.search);
    const name = view.querySelector("span").textContent.trim();
    status.hidden = true;
    const timer = setTimeout(() => {
      if (id !== request) return;
      status.textContent = detail ? "正在载入 4K 图片…" : "正在载入图片…";
      status.hidden = false;
    }, 350);
    try {
      await Promise.all(sources.map((src, i) => {
        if (images[i].getAttribute("src") === src && images[i].naturalWidth) return;
        const img = new Image();
        img.src = src;
        return img.decode();
      }));
      if (id !== request) return;
      images.forEach((img, i) => {
        img.src = sources[i];
        img.alt = [title, name, labels[i]].join(" · ");
        const label = selectors[i].parentElement;
        label.querySelector("span").textContent = labels[i];
        if (counts.size) {
          const n = counts.get(view)[next[i]];
          const q = quads.get(view)?.[next[i]];
          const sourceCount = q == null ? "" : number.format(q) + ' 四边面\nUE ';
          label.querySelector(".compare-count").textContent = n == null ? "" : sourceCount + number.format(n) + " 三角面";
        }
      });
      // 与已解码的图片一同更新。两边都有面数时，缩略图跟随右图。
      for (const [thumb, row] of counts) {
        const values = quads.get(thumb) ?? row;
        const n = values[next[1]] ?? values[next[0]];
        const unit = quads.has(thumb) ? " 四边面" : " 面";
        thumb.querySelector(".thumb-count").textContent = n == null ? "" : number.format(n) + unit;
      }
      current.removeAttribute("aria-current");
      current = view;
      models = next;
      current.setAttribute("aria-current", "true");
      caption.textContent = name;
      if (detailText) detailText.textContent = view.dataset.detail;
      status.hidden = true;
      reveal(current);
    } catch {
      if (id !== request) return;
      selectors.forEach((select, i) => { select.value = models[i]; });
      selected = current;
      status.textContent = "图片未载入，请重试";
      status.hidden = false;
    } finally {
      clearTimeout(timer);
    }
  }

  selectors.forEach((select, i) => {
    select.disabled = false;
    select.addEventListener("change", () => {
      // 选到另一侧正在显示的模型时直接交换左右。
      if (select.value === selectors[1 - i].value) selectors[1 - i].value = models[i];
      render();
    });
  });
  function choose(view, sync = true) {
    selected = view;
    scale = 1;
    transform(0, 0);
    render();
    if (group && sync) {
      figure.dispatchEvent(new CustomEvent("compare-view-change", {
        bubbles: true, detail: { group, view: view.dataset.view }
      }));
    }
  }
  // 联动只切换建筑，保留每组自己的左右选项和滑杆位置。
  if (group) {
    document.addEventListener("compare-view-change", event => {
      if (event.target === figure || event.detail.group !== group) return;
      const view = views.find(link => link.dataset.view === event.detail.view);
      if (view && view !== selected) choose(view, false);
    });
  }
  function stepView(step) {
    choose(views[(views.indexOf(selected) + step + views.length) % views.length]);
  }
  figure.querySelector(".compare-prev").addEventListener("click", () => stepView(-1));
  figure.querySelector(".compare-next").addEventListener("click", () => stepView(1));
  views.forEach(view => view.addEventListener("click", e => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    e.preventDefault();
    choose(view);
  }));

  stage.addEventListener("pointerdown", e => {
    if (!e.isPrimary || e.button !== 0) return;
    const rect = stage.getBoundingClientRect();
    const divider = rect.left + rect.width * range.valueAsNumber / 100;
    const pan = scale > 1 && Math.abs(divider - e.clientX) > 22;
    drag = { pan, rect, x, y, startX: e.clientX, startY: e.clientY };
    stage.setPointerCapture(e.pointerId);
    range.focus({ preventScroll: true });
    if (!pan && e.pointerType !== "touch") split((e.clientX - rect.left) * 100 / rect.width);
  });
  stage.addEventListener("pointermove", e => {
    if (!drag || !stage.hasPointerCapture(e.pointerId)) return;
    const { left, width, height } = drag.rect;
    if (drag.pan) transform(drag.x + (e.clientX - drag.startX) / width, drag.y + (e.clientY - drag.startY) / height);
    else split((e.clientX - left) * 100 / width);
  });
  stage.addEventListener("pointerup", e => {
    if (drag && !drag.pan && stage.hasPointerCapture(e.pointerId)) {
      split((e.clientX - drag.rect.left) * 100 / drag.rect.width);
    }
  });
  stage.addEventListener("lostpointercapture", () => { drag = null; });

  function toggleZoom(cx = 0.5, cy = 0.5) {
    scale = scale === 1 ? 2.5 : 1;
    transform((0.5 - cx) * scale, (0.5 - cy) * scale);
    split(50);
    render();
  }
  zoom.addEventListener("click", () => toggleZoom());
  stage.addEventListener("dblclick", e => {
    const rect = stage.getBoundingClientRect();
    toggleZoom((e.clientX - rect.left) / rect.width, (e.clientY - rect.top) / rect.height);
  });

  function setFull(open) {
    figure.classList.toggle("is-full", open);
    full.setAttribute("aria-pressed", String(open));
    full.querySelector("span").textContent = open ? "退出全屏" : "全屏";
    render();
  }
  figure.addEventListener("fullscreenchange", () => setFull(document.fullscreenElement === figure));
  full.addEventListener("click", async () => {
    if (document.fullscreenElement === figure) return document.exitFullscreen();
    if (figure.classList.contains("is-full")) return setFull(false);
    if (document.fullscreenEnabled) {
      try { await figure.requestFullscreen(); return; }
      catch { /* 部分移动浏览器只允许视频进入原生全屏。 */ }
    }
    setFull(true);
  });
  figure.addEventListener("keydown", e => {
    if (e.key === "Escape" && figure.classList.contains("is-full") && !document.fullscreenElement) setFull(false);
  });

  figure.classList.add("is-interactive");
  split(50);
  reveal(current);
  new ResizeObserver(() => reveal(current)).observe(strip);
}

// 工序图组的原图仍使用作品集原有的大图浏览器。
document.querySelectorAll(".gallery-switch").forEach(controls => {
  const buttons = [...controls.querySelectorAll("button")];
  const panels = [...controls.parentElement.querySelectorAll(".gallery-panel")];
  function show(index) {
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      buttons[i].setAttribute("aria-pressed", String(i === index));
    });
  }
  const sync = controls.parentElement.dataset.gallerySync;
  const find = key => buttons.findIndex(b => b.dataset.model === key);
  buttons.forEach((button, index) => button.addEventListener("click", () => {
    show(index);
    if (sync) controls.dispatchEvent(new CustomEvent("compare-view-change", {
      bubbles: true, detail: { group: sync, view: button.dataset.model }
    }));
  }));
  if (sync) {
    document.addEventListener("compare-view-change", event => {
      if (event.target === controls || event.detail.group !== sync) return;
      const index = find(event.detail.view);
      if (index >= 0) show(index);
    });
  }
  const linked = [...document.querySelectorAll(".comparison[data-sync]")].find(f => f.dataset.sync === sync);
  show(Math.max(0, find(linked?.querySelector("[aria-current]")?.dataset.view)));
  controls.hidden = false;
});
