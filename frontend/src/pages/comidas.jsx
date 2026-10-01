import { useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Formulario, Pagina, Rejilla, Tarjeta } from "../components/ui";
import { API } from "../config";

function Comidas({ residenteId, regresar }) {
    const [desayuno, setDesayuno] = useState("");
    const [colacion1, setColacion1] = useState("");
    const [comida, setComida] = useState("");
    const [colacion2, setColacion2] = useState("");
    const [cena, setCena] = useState("");
    const [ingresoLiquidoTurno, setIngresoLiquidoTurno] = useState("");
    const [ingresoEnsureTurno, setIngresoEnsureTurno] = useState("");
    const [mensaje, setMensaje] = useState("");

    async function registrarComidas(e) {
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
                `${API}/residentes/${residenteId}/comidas`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },
                    body: JSON.stringify({
                        desayuno,
                        colacion1,
                        comida,
                        colacion2,
                        cena,
                        ingreso_liquido_turno: ingresoLiquidoTurno,
                        ingreso_ensure_turno: ingresoEnsureTurno
                    })
                }
            );

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(datos.detail || "Error al registrar los datos de comida."
                );
            }

            setMensaje("Datos de comida registrados correctamente.");
            setDesayuno("");
            setColacion1("");
            setComida("");
            setColacion2("");
            setCena("");
            setIngresoLiquidoTurno("");
            setIngresoEnsureTurno("");

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        }
    }

    return (
        <Pagina
            titulo="🍽️ Registro de comidas"
            ancho="max-w-3xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario onSubmit={registrarComidas}>
                    <Rejilla>
                        <Campo etiqueta="Desayuno" type="text" placeholder="Describe el desayuno" value={desayuno}
                            onChange={(e) => setDesayuno(e.target.value)} required
                        />

                        <Campo etiqueta="Colación 1" type="text" placeholder="Describe la colación" value={colacion1}
                            onChange={(e) => setColacion1(e.target.value)} required
                        />

                        <Campo etiqueta="Comida" type="text" placeholder="Describe la comida" value={comida}
                            onChange={(e) => setComida(e.target.value)} required
                        />

                        <Campo etiqueta="Colación 2" type="text" placeholder="Describe la colación" value={colacion2}
                            onChange={(e) => setColacion2(e.target.value)} required
                        />

                        <Campo etiqueta="Cena" type="text" placeholder="Describe la cena" value={cena}
                            onChange={(e) => setCena(e.target.value)} required
                        />
                    </Rejilla>

                    <Rejilla>
                        <Campo etiqueta="Ingreso líquido en el turno" type="text" placeholder="Cantidad de líquidos"
                            value={ingresoLiquidoTurno}
                            onChange={(e) => setIngresoLiquidoTurno(e.target.value)} required
                        />

                        <Campo etiqueta="Ingreso de Ensure en el turno" type="text" placeholder="Cantidad de Ensure"
                            value={ingresoEnsureTurno}
                            onChange={(e) => setIngresoEnsureTurno(e.target.value)} required
                        />
                    </Rejilla>

                    <Aviso>{mensaje}</Aviso>

                    <Boton type="submit">Guardar comidas</Boton>
                </Formulario>
            </Tarjeta>
        </Pagina>
    );
}

export default Comidas;
