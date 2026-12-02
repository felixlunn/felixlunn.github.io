import { useEffect, useRef } from "react";

/**
 * The divider between the map and the panel on its right: drag it (or focus it and use the arrow keys) to make the
 * panel wider or narrower; double-click to go back to the standard width. The width is shared by every view and
 * remembered in this browser (as the CSS variable --foi-detail-w on the page).
 */

const KEY = "foi.detailWidth";
const MIN = 320; // narrowest panel
const MIN_MAP = 280; // narrowest map beside it
const STEP = 32;

function apply(width: number | null) {
  const root = document.documentElement;
  if (width === null) root.style.removeProperty("--foi-detail-w");
  else root.style.setProperty("--foi-detail-w", `${Math.round(width)}px`);
}

function save(width: number | null) {
  try {
    if (width === null) localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, String(Math.round(width)));
  } catch { /* remembered for this visit only */ }
}

/** The width saved earlier in this browser, put back once when the section loads. */
export function restoreDetailWidth() {
  try {
    const w = Number(localStorage.getItem(KEY));
    if (Number.isFinite(w) && w >= MIN) apply(w);
  } catch { /* storage blocked: standard width */ }
}

export function DetailResizer() {
  const el = useRef<HTMLDivElement>(null);
  const width = useRef<number | null>(null);

  const clamp = (w: number) => {
    const main = el.current?.closest(".foi-main") as HTMLElement | null;
    const max = main ? main.getBoundingClientRect().width - MIN_MAP : 1200;
    return Math.max(MIN, Math.min(max, w));
  };
  const current = () => (el.current?.closest(".foi-main")?.querySelector(".foi-detail") as HTMLElement | null)?.getBoundingClientRect().width ?? 420;

  useEffect(() => {
    // Keep the panel within the window when it shrinks.
    const onResize = () => { if (width.current !== null) { width.current = clamp(width.current); apply(width.current); } };
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    const main = el.current?.closest(".foi-main") as HTMLElement | null;
    if (!main) return;
    e.preventDefault();
    el.current!.setPointerCapture(e.pointerId);
    document.body.classList.add("foi-resizing");
    const right = main.getBoundingClientRect().right;
    const move = (ev: PointerEvent) => { width.current = clamp(right - ev.clientX); apply(width.current); };
    const up = () => {
      el.current?.removeEventListener("pointermove", move);
      el.current?.removeEventListener("pointerup", up);
      document.body.classList.remove("foi-resizing");
      save(width.current);
    };
    el.current!.addEventListener("pointermove", move);
    el.current!.addEventListener("pointerup", up);
  };
  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    width.current = clamp(current() + (e.key === "ArrowLeft" ? STEP : -STEP));
    apply(width.current);
    save(width.current);
  };
  const reset = () => { width.current = null; apply(null); save(null); };

  return (
    <div ref={el} className="foi-resizer" role="separator" aria-orientation="vertical" aria-label="Resize the panel" tabIndex={0}
      title="Drag to resize the panel · double-click to reset" onPointerDown={onPointerDown} onKeyDown={onKeyDown} onDoubleClick={reset} />
  );
}
