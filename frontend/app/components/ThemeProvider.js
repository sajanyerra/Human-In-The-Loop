"use client";

import { createContext, useContext, useEffect, useState } from "react";
const ThemeContext = createContext({ theme: "light", toggleTheme: () => {} });
export function useTheme() { return useContext(ThemeContext); }

export default function ThemeProvider({ children }) {
  const [theme, setTheme] = useState("light");
  useEffect(() => {
    const initial = document.documentElement.getAttribute("data-theme") || "light";
    setTheme(initial);
  }, []);
  const toggleTheme = () => {
    setTheme((prev) => {
      const next = prev === "light" ? "dark" : "light";
      localStorage.setItem("hitl-theme", next);
      document.documentElement.setAttribute("data-theme", next);
      return next;
    });
  };
  return <ThemeContext.Provider value={{ theme, toggleTheme }}>{children}</ThemeContext.Provider>;
}
