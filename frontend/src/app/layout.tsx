import type { Metadata } from "next";
import { DM_Mono, Fraunces, Manrope } from "next/font/google";
import "./globals.css";
import { RonaProvider } from "@/components/RonaContext";

const fraunces = Fraunces({
  subsets: ["latin"],
  variable: "--font-editorial",
  display: "swap",
});

const manrope = Manrope({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const dmMono = DM_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "RONA — Customer & Commerce Intelligence Platform",
  description:
    "Every Customer Has a Story. Open-source customer analytics, business intelligence, predictive ML, recommendation systems, experimentation, causal uplift, and retail operations.",
  manifest: "/manifest.webmanifest",
  icons: {
    icon: "/brand/favicon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${fraunces.variable} ${manrope.variable} ${dmMono.variable}`}>
      <body className="min-h-screen antialiased">
        <RonaProvider>{children}</RonaProvider>
      </body>
    </html>
  );
}
