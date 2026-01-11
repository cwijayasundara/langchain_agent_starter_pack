import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LangChain Agent",
  description: "AI Agent powered by LangChain",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
