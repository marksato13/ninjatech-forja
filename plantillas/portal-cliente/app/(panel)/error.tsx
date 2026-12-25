"use client";

export default function Fallo({ retry }: { error: Error; retry: () => void }) {
  return (
    <div className="vacio" role="alert">
      <h1>No pudimos cargar esta página</h1>
      <p>El servicio no respondió. Sus datos siguen guardados.</p>
      <button className="boton" onClick={() => retry()}>
        Volver a cargar
      </button>
    </div>
  );
}
