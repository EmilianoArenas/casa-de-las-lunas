import { auth } from "../firebase/config";
import { API } from "../config";

// borra un registro recien guardado; el backend solo lo permite a quien lo guardo y por unos minutos
export async function deshacerRegistro(residenteId, tipo, registroId) {
    const usuario = auth.currentUser;
    if (!usuario) throw new Error("No hay una sesión iniciada.");

    const token = await usuario.getIdToken();
    const respuesta = await fetch(`${API}/residentes/${residenteId}/registros/${tipo}/${registroId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
    });
    const datos = await respuesta.json();
    if (!respuesta.ok) throw new Error(datos.detail || "No se pudo deshacer el registro.");
    return datos;
}
