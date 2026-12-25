import type { MetadataRoute } from "next";
import { sitio } from "@/contenido/cargar";

export const dynamic = "force-static";

/** La plantilla tiene una sola página. Si añades otra, decláralas todas aquí. */
export default function sitemap(): MetadataRoute.Sitemap {
  return [{ url: new URL("/", sitio.seo.url).href }];
}
