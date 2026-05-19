import "./globals.css";
import Sidebar from "./components/Sidebar";
import ThemeProvider from "./components/ThemeProvider";

export const metadata = {
  title: "HITL Approval Layer",
  description: "Self-hosted human-in-the-loop approval middleware",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{
          __html: `(function(){var t=localStorage.getItem("hitl-theme");if(!t){t=window.matchMedia("(prefers-color-scheme:dark)").matches?"dark":"light"}document.documentElement.setAttribute("data-theme",t)})()`,
        }} />
      </head>
      <body>
        <ThemeProvider>
          <div className="app-shell">
            <Sidebar />
            <div className="main-content">{children}</div>
          </div>
        </ThemeProvider>
      </body>
    </html>
  );
}
