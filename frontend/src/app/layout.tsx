import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Lens — Visual Discovery Search Engine",
  description:
    "Independent, privacy-respecting visual discovery and search platform.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#111214",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#111214] text-[#F5F5F3] antialiased">
        {children}
      </body>
    </html>
  );
}
