import type { Metadata } from "next";
import "./globals.css";

// Thông tin metadata chung cho toàn bộ ứng dụng Next.js 15
export const metadata: Metadata = {
  title: "Auth API Demo — Next.js 15 + FastAPI",
  description: "Hệ thống xác thực & quản lý người dùng đóng gói với Docker",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
