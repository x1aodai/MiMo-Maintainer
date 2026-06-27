import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Maintainer Workbench',
  description: 'Security-first OSS maintainer workflow automation'
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
