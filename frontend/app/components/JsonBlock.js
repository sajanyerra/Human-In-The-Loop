"use client";

import { useState } from "react";

export default function JsonBlock({ data }) {
  const [open, setOpen] = useState(false);

  const formatted = (() => {
    try {
      const parsed = typeof data === "string" ? JSON.parse(data) : data;
      return JSON.stringify(parsed, null, 2);
    } catch { return String(data); }
  })();

  return (
    <div className="json-section-hero">
      <button className="json-toggle-hero" onClick={() => setOpen(!open)}>
        <span>{open ? "\u25BC" : "\u25B6"}</span>
        {open ? "Hide raw data" : "Show raw data"}
      </button>
      {open && <div className="json-block-hero"><pre>{formatted}</pre></div>}
    </div>
  );
}
