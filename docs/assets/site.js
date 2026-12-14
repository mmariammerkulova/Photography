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
