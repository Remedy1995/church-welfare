import type { Metadata } from "next";
import "./styles.css";

export const metadata: Metadata = {
  title: "Church Welfare Records",
  description: "Manage church welfare member contributions and assistance records.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
