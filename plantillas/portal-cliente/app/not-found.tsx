import { connection } from "next/server";
import NoEncontrado from "./(panel)/not-found";

export default async function Pagina() {
  await connection();
  return (
    <main className="acceso">
      <NoEncontrado />
    </main>
  );
}
