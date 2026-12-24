import type { MetadataRoute } from "next";
import { sitio } from "@/contenido/sitio";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  return [{ url: new URL("/", sitio.seo.url).href }];
}
