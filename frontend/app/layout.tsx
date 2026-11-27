import "./globals.css";
export const metadata = { title: "STR Search | Rep console" };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (<html lang="en"><body>{children}</body></html>);
}
