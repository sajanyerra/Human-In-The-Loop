import "./globals.css";
import Header from "./components/Header";

export const metadata = {
  title: "HITL Approvals",
  description: "Human-in-the-Loop approval workflow",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <Header />
        <main>{children}</main>
      </body>
    </html>
  );
}
