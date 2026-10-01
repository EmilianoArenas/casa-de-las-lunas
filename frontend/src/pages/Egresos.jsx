import { useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Formulario, Pagina, Selector, Tarjeta } from "../components/ui";
import { API } from "../config";

function Egresos({ residenteId, regresar }) {

    const [orina, setOrina] = useState("");
    const [heces, setHeces] = useState("");
    const [vomito, setVomito] = useState("");
    const [turno, setTurno] = useState("");

    const [mensaje, setMensaje] = useState("");

    async function registrarEgresos(e) {
        e.preventDefault();
        setMensaje("");
        try {

            const usuario = auth.currentUser;

            if (!usuario) {
                setMensaje("No hay una sesión iniciada.");
                return;
            }

            const token = await usuario.getIdToken();

            const respuesta = await fetch(
                `${API}/residentes/${residenteId}/egresos`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },

                    body: JSON.stringify({
                        orina,
                        heces,
                        vomito,
                        turno
                    })
                }
            );

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(datos.detail || "Error al registrar los egresos.");
            }

            setMensaje("Datos de egresos registrados correctamente.");

            setOrina("");
            setHeces("");
            setVomito("");
            setTurno("");

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        }
    }
    return (
        <Pagina
            titulo="🚽 Registro de egresos"
            ancho="max-w-2xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario onSubmit={registrarEgresos}>
                    <Campo etiqueta="Orina" type="text" placeholder="Cantidad o descripción" value={orina}
                        onChange={(e) => setOrina(e.target.value)} required
                    />

                    <Campo etiqueta="Heces" type="text" placeholder="Cantidad o descripción" value={heces}
                        onChange={(e) => setHeces(e.target.value)} required
                    />

                    <Campo etiqueta="Vómito" type="text" placeholder="Cantidad o descripción" value={vomito}
                        onChange={(e) => setVomito(e.target.value)} required
                    />

                    <Selector etiqueta="Turno" value={turno}
                        onChange={(e) => setTurno(e.target.value)} required
                    >
                        <option value="">Selecciona el turno</option>

                        <option value="Matutino">Matutino</option>
                        <option value="Vespertino">Vespertino</option>
                        <option value="Nocturno">Nocturno</option>
                    </Selector>

                    <Aviso>{mensaje}</Aviso>

                    <Boton type="submit">Guardar egresos</Boton>
                </Formulario>
            </Tarjeta>
        </Pagina>
    );
}

export default Egresos;
