import { desdeCualquierPagina, sitio } from "@/contenido/cargar";

export function Cabecera() {
  const { marca, navegacion } = sitio;

  return (
    <header className="cabecera">
      <div className="contenedor">
        <div className="marca">
          {marca.logotipo ? (
            // El texto alternativo es el nombre: el logotipo lo sustituye.
            // eslint-disable-next-line @next/next/no-img-element -- la exportación estática no optimiza imágenes
            <img src={marca.logotipo.ruta} width={marca.logotipo.ancho} height={marca.logotipo.alto} alt={marca.nombre} />
          ) : (
            <strong translate="no">{marca.nombre}</strong>
          )}
          <span>{marca.descriptor}</span>
        </div>
        <nav aria-label="Principal">
          <ul>
            {navegacion.map((elemento) => (
              <li key={elemento.destino}>
                <a href={desdeCualquierPagina(elemento.destino)}>{elemento.etiqueta}</a>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </header>
  );
}
