import { useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, AreaTexto, Boton, Campo, Formulario, Pagina, Rejilla, Selector, Tarjeta } from "../components/ui";
import { API } from "../config";

function DatosSalud({ residenteId, regresar }) {

    const [frecuenciaCardiaca, setFrecuenciaCardiaca] = useState("");
    const [frecuenciaRespiratoria, setFrecuenciaRespiratoria] = useState("");
    const [tensionArterial, setTensionArterial] = useState("");
    const [saturacionOxigeno, setSaturacionOxigeno] = useState("");
    const [glucosa, setGlucosa] = useState("");
    const [temperatura, setTemperatura] = useState("");
    const [comentarios, setComentarios] = useState("");
    const [turno, setTurno] = useState("");
    const [fecha, setFecha] = useState("");
    const [mensaje, setMensaje] = useState("");

    async function registrarDatosSalud(e) {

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
                `${API}/residentes/${residenteId}/salud`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },

                    body: JSON.stringify({
                        frecuencia_cardiaca: frecuenciaCardiaca,
                        frecuencia_respiratoria: frecuenciaRespiratoria,
                        tension_arterial: tensionArterial,
                        saturacion_oxigeno: saturacionOxigeno,
                        glucosa: glucosa,
                        temperatura: temperatura,
                        comentarios: comentarios,
                        turno: turno,
                        fecha: fecha
                    })
                }
            );

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    datos.detail || "Error al registrar los datos de salud."
                );
            }

            setMensaje("Datos de salud registrados correctamente.");
            setFrecuenciaCardiaca("");
            setFrecuenciaRespiratoria("");
            setTensionArterial("");
            setSaturacionOxigeno("");
            setGlucosa("");
            setTemperatura("");
            setComentarios("");
            setTurno("");
            setFecha("");

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        }
    }

    return (
        <Pagina
            titulo="❤️ Datos de salud"
            ancho="max-w-3xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario onSubmit={registrarDatosSalud}>
                    <Rejilla>
                        <Campo etiqueta="Frecuencia cardiaca" type="text" placeholder="Ej. 72" value={frecuenciaCardiaca}
                            onChange={(e) => setFrecuenciaCardiaca(e.target.value)} required
                        />
                        <Campo etiqueta="Frecuencia respiratoria" type="text" placeholder="Ej. 16" value={frecuenciaRespiratoria}
                            onChange={(e) => setFrecuenciaRespiratoria(e.target.value)} required
                        />
                        <Campo etiqueta="Tensión arterial" type="text" placeholder="Ej. 120/80" value={tensionArterial}
                            onChange={(e) => setTensionArterial(e.target.value)} required
                        />
                        <Campo etiqueta="Saturación de oxígeno" type="text" placeholder="Ej. 96" value={saturacionOxigeno}
                            onChange={(e) => setSaturacionOxigeno(e.target.value)} required
                        />
                        <Campo etiqueta="Glucosa" type="text" placeholder="Ej. 100" value={glucosa}
                            onChange={(e) => setGlucosa(e.target.value)} required
                        />
                        <Campo etiqueta="Temperatura" type="text" placeholder="Ej. 36.5" value={temperatura}
                            onChange={(e) => setTemperatura(e.target.value)} required
                        />
                    </Rejilla>

                    <AreaTexto etiqueta="Comentarios" rows="3" placeholder="Comentarios" value={comentarios}
                        onChange={(e) => setComentarios(e.target.value)}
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

                    <Boton type="submit">Guardar datos de salud</Boton>
                </Formulario>
            </Tarjeta>
        </Pagina>
    );
}

export default DatosSalud;
