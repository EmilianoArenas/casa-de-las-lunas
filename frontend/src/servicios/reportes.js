import { auth } from "../firebase/config";
import { API } from "../config";

async function token() {
    const usuario = auth.currentUser;
    if (!usuario) throw new Error("No hay una sesión iniciada.");
    return usuario.getIdToken();
}

// "genera un reporte de María López del 1 al 7 de octubre"
// -> { listo, residente: { id, nombre_completo }, fecha_inicio, fecha_fin, mensaje, dictado }
export async function interpretarPedido(texto) {
    const respuesta = await fetch(`${API}/reportes/interpretar`, {
        method: "POST",
        headers: { Authorization: `Bearer ${await token()}`, "Content-Type": "application/json" },
        body: JSON.stringify({ texto }),
    });
    const datos = await respuesta.json();
    if (!respuesta.ok) throw new Error(datos.detail || "No pude entender el pedido.");
    return datos;
}

// descarga el PDF (un dia) o el ZIP (varios dias)
export async function descargarReporte({ nombre, fechaInicio, fechaFin, residenteId }) {
    const parametros = new URLSearchParams({
        nombre_paciente: nombre,
        fecha_inicio: fechaInicio,
        fecha_fin: fechaFin,
    });
    if (residenteId) parametros.set("residente_id", residenteId);

    const respuesta = await fetch(`${API}/reportes/generar?${parametros}`, {
        headers: { Authorization: `Bearer ${await token()}` },
    });
    if (!respuesta.ok) {
        const error = await respuesta.json().catch(() => ({}));
        throw new Error(error.detail || "Error al generar el reporte.");
    }

    const url = window.URL.createObjectURL(await respuesta.blob());
    const enlace = document.createElement("a");
    enlace.href = url;
    enlace.download =
        fechaInicio === fechaFin
            ? `reporte_${nombre}_${fechaInicio}.pdf`
            : `reportes_${nombre}_${fechaInicio}_${fechaFin}.zip`;
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
    window.URL.revokeObjectURL(url);
}
