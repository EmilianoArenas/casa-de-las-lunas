import { useState } from "react";
import { auth } from "../firebase/config";
import {Aviso,Boton,Campo,Formulario,Pagina,Selector,Tarjeta} from "../components/ui";
import { API } from "../config";

function Egresos({ residenteId, regresar }) {
    const [orina, setOrina] = useState("");
    const [heces, setHeces] = useState("");
    const [vomito, setVomito] = useState("");
    const [turno, setTurno] = useState("");
    const [egresosConfirmar, setEgresosConfirmar] = useState(false);
    const [mensaje, setMensaje] = useState("");
    const [guardando, setGuardando] = useState(false);

    async function registrarEgresos() {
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
                throw new Error(
                    datos.detail || "Error al registrar los egresos."
                );
            }

            setMensaje("Datos de egresos registrados correctamente.");

            setOrina("");
            setHeces("");
            setVomito("");
            setTurno("");

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        } finally {
            setGuardando(false);
        }
    }

    return (
        <Pagina
            titulo="🚽 Registro de egresos"
            ancho="max-w-2xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario
                    onSubmit={(e) => {
                        e.preventDefault();
                        setMensaje("");
                        setEgresosConfirmar(true);
                    }}
                >
                    <Campo
                        etiqueta="Orina"
                        type="text"
                        placeholder="Cantidad o descripción"
                        value={orina}
                        onChange={(e) => setOrina(e.target.value)}
                        required
                    />

                    <Campo
                        etiqueta="Heces"
                        type="text"
                        placeholder="Cantidad o descripción"
                        value={heces}
                        onChange={(e) => setHeces(e.target.value)}
                        required
                    />

                    <Campo
                        etiqueta="Vómito"
                        type="text"
                        placeholder="Cantidad o descripción"
                        value={vomito}
                        onChange={(e) => setVomito(e.target.value)}
                        required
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
                        Revisar egresos
                    </Boton>
                </Formulario>
            </Tarjeta>

            {egresosConfirmar && (
                <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
                    <div
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="titulo-egresos"
                        className="my-auto w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl"
                    >
                        <h2
                            id="titulo-egresos"
                            className="text-xl font-bold text-gray-800"
                        >
                            Confirmar egresos
                        </h2>

                        <p className="mt-2 text-gray-600">
                            Revisa la información antes de guardarla.
                        </p>

                        <div className="mt-5 flex flex-col gap-3">
                            <div className="rounded-lg bg-gray-50 p-3">
                                <p className="text-sm text-gray-500">Orina</p>
                                <p className="mt-1 break-words font-semibold text-gray-800">
                                    {orina}
                                </p>
                            </div>

                            <div className="rounded-lg bg-gray-50 p-3">
                                <p className="text-sm text-gray-500">Heces</p>
                                <p className="mt-1 break-words font-semibold text-gray-800">
                                    {heces}
                                </p>
                            </div>

                            <div className="rounded-lg bg-gray-50 p-3">
                                <p className="text-sm text-gray-500">Vómito</p>
                                <p className="mt-1 break-words font-semibold text-gray-800">
                                    {vomito}
                                </p>
                            </div>

                            <div className="rounded-lg bg-gray-50 p-3">
                                <p className="text-sm text-gray-500">Turno</p>
                                <p className="mt-1 font-semibold text-gray-800">
                                    {turno}
                                </p>
                            </div>
                        </div>

                        <p className="mt-4 text-sm text-gray-600">
                            ¿Confirmas que estos datos de egresos son correctos?
                        </p>

                        <div className="mt-6 flex flex-wrap justify-end gap-3">
                            <button
                                type="button"
                                onClick={() => setEgresosConfirmar(false)}
                                disabled={guardando}
                                className="rounded-xl border border-gray-300 px-5 py-2 text-gray-700 hover:bg-gray-100 disabled:opacity-50"
                            >
                                Corregir
                            </button>

                            <button
                                type="button"
                                onClick={async () => {
                                    setEgresosConfirmar(false);
                                    await registrarEgresos();
                                }}
                                disabled={guardando}
                                className="rounded-xl bg-blue-700 px-5 py-2 font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
                            >
                                {guardando
                                    ? "Guardando..."
                                    : "Confirmar y guardar"}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </Pagina>
    );
}

export default Egresos;
