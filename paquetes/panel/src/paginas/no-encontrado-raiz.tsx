import { connection } from "next/server";
import NoEncontrado from "./no-encontrado.tsx";

export default async function Pagina() {
  await connection();
  return (
    <main className="acceso">
      <NoEncontrado />
    </main>
  );
}
