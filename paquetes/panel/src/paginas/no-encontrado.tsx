import Link from "next/link";

export default function NoEncontrado() {
  return (
    <div className="vacio">
      <h1>Esta página no existe o no tiene acceso a ella</h1>
      <Link href="/">Ir al inicio</Link>
    </div>
  );
}
