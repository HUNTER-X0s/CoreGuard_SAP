import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains",
});

export const metadata: Metadata = {
  title: "CoreGuard SAP | Clean Core & Change Governance",
  description:
    "Enterprise SAP S/4HANA code quality assessment, Basis incident diagnostics, risk analysis, and governed transport sign-off.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${jetbrainsMono.variable}`}>
      <body className="font-sans antialiased bg-[#f7f8fa] text-slate-900 min-h-screen selection:bg-blue-500/15 selection:text-blue-950">
        {children}
      </body>
    </html>
  );
}
