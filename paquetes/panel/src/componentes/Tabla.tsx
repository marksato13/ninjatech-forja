type Props = {
  /** Lo que anuncia el lector de pantalla al llegar a la tabla. */
  titulo: string;
  /** Una columna de botones lleva el nombre vacío. */
  columnas: string[];
  /** Columnas de cifras, alineadas a la derecha. */
  cifras?: number[];
  filas: { id: string; celdas: React.ReactNode[] }[];
  /** Qué se ve cuando no hay filas: por qué está vacío y qué hacer. */
  vacio: React.ReactNode;
};

/**
 * Tabla que en poco espacio pasa a fichas, con el nombre de la columna junto a cada dato.
 * Los `role` van escritos porque cambiar `display` les quita el significado a las celdas.
 */
export function Tabla({ titulo, columnas, cifras = [], filas, vacio }: Props) {
  if (filas.length === 0) return <div className="vacio">{vacio}</div>;
  return (
    <div className="tabla">
      <table role="table">
        <caption className="oculto">{titulo}</caption>
        <thead role="rowgroup">
          <tr role="row">
            {columnas.map((columna, i) => (
              <th key={i} role="columnheader" scope="col" data-cifra={cifras.includes(i) || undefined}>
                {columna || <span className="oculto">Acciones</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody role="rowgroup">
          {filas.map((fila) => (
            <tr key={fila.id} role="row">
              {fila.celdas.map((celda, i) =>
                i === 0 ? (
                  <th key={i} role="rowheader" scope="row">
                    {celda}
                  </th>
                ) : (
                  <td key={i} role="cell" data-columna={columnas[i]} data-cifra={cifras.includes(i) || undefined}>
                    {celda}
                  </td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
