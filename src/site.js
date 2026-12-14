// Full-size viewer: opens any photograph, arrows move within its section.
(() => {
  const dlg = document.querySelector(".viewer");
  if (!dlg || typeof dlg.showModal !== "function") return;
  const img = dlg.querySelector("img");
  const cap = dlg.querySelector("figcaption");
  let list = [], at = 0, opener = null;

  const show = (i) => {
    at = (i + list.length) % list.length;
    const a = list[at];
    img.src = a.href;
    img.alt = a.querySelector("img")?.alt || "";
    cap.textContent = a.dataset.caption || "";
    const single = list.length < 2;
    dlg.querySelector(".v-prev").hidden = single;
    dlg.querySelector(".v-next").hidden = single;
  };

  document.addEventListener("click", (ev) => {
    const a = ev.target.closest("a.zoom");
    if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    ev.preventDefault();
    const scope = a.closest(".section") || document;
    list = [...scope.querySelectorAll("a.zoom")];
    opener = a;
    show(list.indexOf(a));
    dlg.showModal();
  });

  dlg.querySelector(".v-close").addEventListener("click", () => dlg.close());
  dlg.querySelector(".v-prev").addEventListener("click", () => show(at - 1));
  dlg.querySelector(".v-next").addEventListener("click", () => show(at + 1));
  dlg.addEventListener("click", (ev) => { if (ev.target === dlg) dlg.close(); });
  dlg.addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowLeft") show(at - 1);
    if (ev.key === "ArrowRight") show(at + 1);
  });
  dlg.addEventListener("close", () => { img.removeAttribute("src"); opener?.focus(); });
})();

// Always open the home page on the cover: no restored scroll position, and a
// reload drops any #section left in the address. Links that point at a section
// from another page (chapter -> #contents) still land where they point.
(() => {
  if (!document.body.classList.contains("home")) return;
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  const nav = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
  const fromOtherPage = nav && nav.type === "navigate" && document.referrer && new URL(document.referrer).pathname !== location.pathname;
  if (location.hash && fromOtherPage) return;
  if (location.hash) history.replaceState(null, "", location.pathname + location.search);
  const top = () => window.scrollTo(0, 0);
  top();
  window.addEventListener("load", top, { once: true });
})();
