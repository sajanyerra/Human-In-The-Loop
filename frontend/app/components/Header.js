"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export default function Header() {
  const pathname = usePathname();

  return (
    <header className="header">
      <Link href="/" className="header-title" style={{ textDecoration: "none" }}>
        HITL Approvals
      </Link>
      <nav className="header-nav">
        <Link href="/" className={pathname === "/" ? "active" : ""}>
          Inbox
        </Link>
      </nav>
    </header>
  );
}
