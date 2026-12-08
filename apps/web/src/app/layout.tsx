import type { Metadata } from "next";
import "@fontsource/be-vietnam-pro/vietnamese-400.css";
import "@fontsource/be-vietnam-pro/latin-400.css";
import "@fontsource/be-vietnam-pro/vietnamese-600.css";
import "@fontsource/be-vietnam-pro/latin-600.css";
import "@fontsource/literata/vietnamese-400.css";
import "@fontsource/literata/latin-400.css";
import "@fontsource/literata/vietnamese-400-italic.css";
import "@fontsource/literata/latin-400-italic.css";
import "@fontsource/jetbrains-mono/latin-400.css";
import "@fontsource/bricolage-grotesque/600.css"; // not the per-subset files: stacked marks break
import "./globals.css";
import { StickerDefs } from "@/components/Sticker";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "GrammarOS",
  description: "Hệ thống tự học ngữ pháp IELTS cá nhân",
};

const THEME_SCRIPT = `(function(){try{var t=localStorage.getItem("theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(e){}})()`;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // the inline script applies a saved light/dark choice before first paint (Next guide: preventing-flash-before-hydration)
    <html lang="vi" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="min-h-dvh bg-paper text-m text-ink antialiased">
        <StickerDefs />
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
