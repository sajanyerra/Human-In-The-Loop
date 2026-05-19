"use client";

import { useState } from "react";

export default function JsonBlock({ data }) {
  const [open, setOpen] = useState(false);

  const formatted = (() => {
    try {
      const parsed = typeof data === "string" ? JSON.parse(data) : data;
      return JSON.stringify(parsed, null, 2);
    } catch {
      return data;
    }
  })();

  return (
    <div className="json-toggle">
      <button className="json-toggle-btn" onClick={() => setOpen(!open)}>
        <span>{open ? "\u25BC" : "\u25B6"}</span>
        {open ? "Hide raw JSON" : "Show raw JSON"}
      </button>
      {open && (
        <div className="json-block">
          <pre>{formatted}</pre>
        </div>
      )}
    </div>
  );
}
