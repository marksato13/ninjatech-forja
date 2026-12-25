export type Tono = "neutro" | "activo" | "aviso" | "correcto" | "riesgo";

/** El estado se entiende por el texto. La marca y el color solo ayudan a encontrarlo. */
export function Estado({ tono, children }: { tono: Tono; children: React.ReactNode }) {
  return (
    <span className="estado" data-tono={tono}>
      {children}
    </span>
  );
}
