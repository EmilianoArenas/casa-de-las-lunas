import { useEffect, useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, Boton, Pagina, Tarjeta } from "../components/ui";
import { API } from "../config";

function Principal({ cerrarSesion ,irADatosSalud,irAEgresos,irAComidas,irAMedicamentos,irADatosResidente}) {

    const [residentes, setResidentes] = useState([]);
    const [mensaje, setMensaje] = useState("");

    useEffect(() => {obtenerResidentes();}, []);

    async function obtenerResidentes() {

        try {
            const usuario = auth.currentUser;

            if (!usuario) {
                setMensaje("No hay una sesión iniciada.");
                return;
            }
            const token = await usuario.getIdToken();

            const respuesta = await fetch(
                `${API}/residentes`,
                {
                    method: "GET",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(datos.detail || "Error al obtener residentes");
            }
            console.log("RESIDENTES RECIBIDOS:", datos);
            setResidentes(datos);

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        }
    }

    return (
        <Pagina
            titulo="👵 Residentes"
            subtitulo="Elige a un residente para registrar o consultar su día."
            ancho="max-w-5xl"
            accion={{ texto: "Cerrar sesión", icono: "salir", alPulsar: cerrarSesion }}
        >
            {mensaje && <div className="mb-6"><Aviso tipo="error">{mensaje}</Aviso></div>}

            <div className="grid gap-6 md:grid-cols-2">
                {residentes.map((residente, index) => (
                    <Tarjeta key={residente.id} retraso={Math.min(index, 6) * 70}>
                        <h2 className="mb-6 font-titulo text-3xl font-bold">
                            {residente.nombre} {residente.apellidos}
                        </h2>

                        <div className="grid grid-cols-2 gap-3">
                            <Boton variante="contorno" onClick={()=>irADatosResidente(residente.id)}>
                                📋 Datos
                            </Boton>

                            <Boton variante="contorno" onClick={() => irAComidas(residente.id)}>
                                🍽️ Comidas
                            </Boton>

                            <Boton variante="contorno" onClick={() => irAEgresos(residente.id)}>
                                🚽 Egresos
                            </Boton>

                            <Boton variante="contorno" onClick={()=>irADatosSalud(residente.id)}>
                                ❤️ Datos salud
                            </Boton>

                            <Boton className="col-span-2" onClick={() => irAMedicamentos(residente.id)}>
                                💊 Medicamentos
                            </Boton>
                        </div>
                    </Tarjeta>
                ))}
            </div>
        </Pagina>
    );
}

export default Principal;
