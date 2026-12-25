/** Lo que una acción devuelve al formulario que la llamó. */
export type EstadoDeFormulario = {
  /** Salió bien: el formulario se vacía y muestra este mensaje. */
  hecho?: string;
  error?: string;
  campos?: Record<string, string>;
  /** La operación es sensible: se piden la clave y el código otra vez. */
  pideIdentidad?: boolean;
  /** Token de activación de una cuenta nueva. Se muestra una sola vez. */
  tokenDeActivacion?: string;
  /** Una clave para otro sistema. También se muestra una sola vez. */
  secreto?: string;
};

export type Accion = (previo: EstadoDeFormulario, datos: FormData) => Promise<EstadoDeFormulario>;
