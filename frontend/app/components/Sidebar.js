"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "./ThemeProvider";

export default function Sidebar() {
  const pathname = usePathname();
  const { theme, toggleTheme } = useTheme();

  return (
    <aside className="sidebar">
      <Link href="/" className="sidebar-brand">
        <span className="sidebar-brand-dot" />
        HITL
      </Link>
      <nav className="sidebar-nav">
        <Link href="/approvals" className={pathname?.startsWith("/approvals") ? "active" : ""}>
          Inbox
        </Link>
        <Link href="/settings/channels" className={pathname?.startsWith("/settings") ? "active" : ""}>
          Settings
        </Link>
      </nav>
      <div className="sidebar-bottom">
        <button className="theme-toggle" onClick={toggleTheme} title={`Switch to ${theme === "light" ? "dark" : "light"} mode`}>
          {theme === "light" ? "\u263E" : "\u2600"}
        </button>
      </div>
    </aside>
  );
}
