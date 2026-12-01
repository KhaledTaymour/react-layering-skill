import { useState, type ReactNode } from "react";

export function CollapsibleSection({ title, children, defaultOpen = false }: { title: string; children: ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  const contentId = `section-${title.toLowerCase().replace(/\s+/g, "-")}`;

  return (
    <section>
      <h3>
        <button type="button" aria-expanded={open} aria-controls={contentId} onClick={() => setOpen((o) => !o)}>
          {title} <span aria-hidden>{open ? "▾" : "▸"}</span>
        </button>
      </h3>
      <div id={contentId} hidden={!open}>
        {children}
      </div>
    </section>
  );
}
