import type { PlanoSitio } from "@/contenido/esquema";

/**
 * Diagrama con lo que el cliente va a revisar u ofrecer.
 *
 * Es una lista anidada de verdad: las líneas las dibuja el CSS, así que un
 * lector de pantalla recorre lo mismo que se ve.
 */
export function Plano({ plano }: { plano: PlanoSitio }) {
  return (
    <figure className="plano">
      <figcaption>{plano.titulo}</figcaption>
      <p className="plano-centro">{plano.centro}</p>
      <ul className="plano-ramas">
        {plano.ramas.map((rama) => (
          <li key={rama.nombre}>
            <span className="plano-rama">{rama.nombre}</span>
            <ul className="plano-elementos">
              {rama.elementos.map((elemento) => (
                <li key={elemento}>{elemento}</li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
    </figure>
  );
}
