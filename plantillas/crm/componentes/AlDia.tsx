"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

const CADA = 60_000;

/** Vuelve a pedir los datos al regresar a la pestaña y cada minuto mientras se mira. */
export function AlDia() {
  const router = useRouter();
  useEffect(() => {
    const pedir = () => document.visibilityState === "visible" && router.refresh();
    const reloj = setInterval(pedir, CADA);
    document.addEventListener("visibilitychange", pedir);
    return () => {
      clearInterval(reloj);
      document.removeEventListener("visibilitychange", pedir);
    };
  }, [router]);
  return null;
}
