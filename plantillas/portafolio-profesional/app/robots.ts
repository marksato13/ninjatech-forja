import type { MetadataRoute } from "next";
import { sitio } from "@/contenido/sitio";

export const dynamic = "force-static";

export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: "*", allow: "/" }, sitemap: new URL("/sitemap.xml", sitio.seo.url).href };
}
