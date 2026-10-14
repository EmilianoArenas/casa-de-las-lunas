
import { useState } from "react";
import { auth } from "../firebase/config";
import {Aviso,AreaTexto,Boton,Campo,Formulario,Pagina,Rejilla,Selector,Tarjeta} from "../components/ui";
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
    const [mensaje, setMensaje] = useState("");
    const [datosConfirmar, setDatosConfirmar] = useState(false);
    const [guardando, setGuardando] = useState(false);

    async function registrarDatosSalud() {
        setMensaje("");
        setGuardando(true);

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
                        turno: turno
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

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        } finally {
            setGuardando(false);
        }
    }

    function cancelarConfirmacion() {
        setDatosConfirmar(false);
    }

    return (
        <Pagina
            titulo="❤️ Datos de salud"
            ancho="max-w-3xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario
                    onSubmit={(e) => {
                        e.preventDefault();
                        setMensaje("");
                        setDatosConfirmar(true);
                    }}
                >
                    <Rejilla>
                        <Campo
                            etiqueta="Frecuencia cardiaca"
                            type="text"
                            placeholder="Ej. 72"
                            value={frecuenciaCardiaca}
                            onChange={(e) => setFrecuenciaCardiaca(e.target.value)}
                            required
                        />

                        <Campo
                            etiqueta="Frecuencia respiratoria"
                            type="text"
                            placeholder="Ej. 16"
                            value={frecuenciaRespiratoria}
                            onChange={(e) => setFrecuenciaRespiratoria(e.target.value)}
                            required
                        />

                        <Campo
                            etiqueta="Tensión arterial"
                            type="text"
                            placeholder="Ej. 120/80"
                            value={tensionArterial}
                            onChange={(e) => setTensionArterial(e.target.value)}
                            required
                        />

                        <Campo
                            etiqueta="Saturación de oxígeno"
                            type="text"
                            placeholder="Ej. 96"
                            value={saturacionOxigeno}
                            onChange={(e) => setSaturacionOxigeno(e.target.value)}
                            required
                        />

                        <Campo
                            etiqueta="Glucosa"
                            type="text"
                            placeholder="Ej. 100"
                            value={glucosa}
                            onChange={(e) => setGlucosa(e.target.value)}
                            required
                        />

                        <Campo
                            etiqueta="Temperatura"
                            type="text"
                            placeholder="Ej. 36.5"
                            value={temperatura}
                            onChange={(e) => setTemperatura(e.target.value)}
                            required
                        />
                    </Rejilla>

                    <AreaTexto
                        etiqueta="Comentarios"
                        rows="3"
                        placeholder="Comentarios"
                        value={comentarios}
                        onChange={(e) => setComentarios(e.target.value)}
                    />

                    <Selector
                        etiqueta="Turno"
                        value={turno}
                        onChange={(e) => setTurno(e.target.value)}
                        required
                    >
                        <option value="">Selecciona el turno</option>
                        <option value="Matutino">Matutino</option>
                        <option value="Vespertino">Vespertino</option>
                        <option value="Nocturno">Nocturno</option>
                    </Selector>

                    {mensaje && <Aviso>{mensaje}</Aviso>}

                    <Boton type="submit">
                        Revisar datos de salud
                    </Boton>
                </Formulario>
            </Tarjeta>

            {datosConfirmar && (
                <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
                    <div
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="titulo-confirmacion"
                        className="my-auto w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl"
                    >
                        <h2
                            id="titulo-confirmacion"
                            className="text-xl font-bold text-gray-800"
                        >
                            Confirmar datos de salud
                        </h2>

                        <p className="mt-2 text-gray-600">
                            Revisa la información antes de guardarla.
                        </p>

                        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
                            <DatoResumen etiqueta="Frecuencia cardiaca" valor={`${frecuenciaCardiaca} lpm`} />
                            <DatoResumen etiqueta="Frecuencia respiratoria" valor={`${frecuenciaRespiratoria} rpm`} />
                            <DatoResumen etiqueta="Tensión arterial" valor={tensionArterial} />
                            <DatoResumen etiqueta="Saturación de oxígeno" valor={`${saturacionOxigeno} %`} />
                            <DatoResumen etiqueta="Glucosa" valor={glucosa} />
                            <DatoResumen etiqueta="Temperatura" valor={`${temperatura} °C`} />
                            <DatoResumen etiqueta="Turno" valor={turno} />

                            <div className="rounded-lg bg-gray-50 p-3 sm:col-span-2">
                                <p className="text-sm text-gray-500">Comentarios</p>
                                <p className="mt-1 break-words text-gray-800">
                                    {comentarios.trim() || "Sin comentarios"}
                                </p>
                            </div>
                        </div>

                        <p className="mt-4 text-sm text-gray-600">
                            ¿Confirmas que estos datos son correctos?
                        </p>

                        <div className="mt-6 flex flex-wrap justify-end gap-3">
                            <button
                                type="button"
                                onClick={cancelarConfirmacion}
                                disabled={guardando}
                                className="rounded-xl border border-gray-300 px-5 py-2 text-gray-700 hover:bg-gray-100 disabled:opacity-50"
                            >
                                Corregir
                            </button>

                            <button
                                type="button"
                                onClick={async () => {
                                    setDatosConfirmar(false);
                                    await registrarDatosSalud();
                                }}
                                disabled={guardando}
                                className="rounded-xl bg-blue-700 px-5 py-2 font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
                            >
                                {guardando ? "Guardando..." : "Confirmar y guardar"}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </Pagina>
    );
}

function DatoResumen({ etiqueta, valor }) {
    return (
        <div className="rounded-lg bg-gray-50 p-3">
            <p className="text-sm text-gray-500">{etiqueta}</p>
            <p className="mt-1 break-words font-semibold text-gray-800">
                {valor}
            </p>
        </div>
    );
}

export default DatosSalud;
