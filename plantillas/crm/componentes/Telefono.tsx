/** Llamar o abrir WhatsApp en el equipo de quien vende. El CRM no manda mensajes por WhatsApp. */
export function Telefono({ numero }: { numero: string }) {
  const digitos = numero.replace(/\D/g, "");
  // Un celular peruano se suele anotar sin el 51, y wa.me lo necesita.
  const internacional = /^9\d{8}$/.test(digitos) ? `51${digitos}` : digitos;
  return (
    <span className="telefono">
      <a href={`tel:${numero.replace(/[^\d+]/g, "")}`}>{numero}</a>
      <a href={`https://wa.me/${internacional}`} target="_blank" rel="noopener noreferrer" aria-label={`WhatsApp a ${numero}, se abre en otra pestaña`}>
        WhatsApp
      </a>
    </span>
  );
}
