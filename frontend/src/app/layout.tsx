import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Loom · 织讯 — 个人高信噪比情报与兴趣终端",
  description: "聚合科技、AI 推理、金融、Crypto 与个人多元兴趣的智能编织与推送平台",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" className="dark" suppressHydrationWarning>
      <body className="antialiased selection:bg-indigo-500/30 selection:text-indigo-200">
        {children}
      </body>
    </html>
  );
}
