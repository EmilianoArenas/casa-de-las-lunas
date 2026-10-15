import { useEffect, useState } from "react";
import { auth } from "../firebase/config";
import {
    Aviso, AreaTexto, Boton, Confirmacion, Dato, DatoResumen, Pagina, Rejilla, Selector, Tarjeta,
} from "../components/ui";
import { API } from "../config";
import { deshacerRegistro } from "../servicios/registros";

function hoyLocal() {
    const hoy = new Date();
    hoy.setMinutes(hoy.getMinutes() - hoy.getTimezoneOffset());
    return hoy.toISOString().slice(0, 10);
}

// el mismo criterio que usa Luna (backend/app/services/medicacion.py): un tratamiento
// suspendido o con la fecha de termino vencida ya no cuenta como activo
function motivoInactivo(medicamento) {
    const estado = (medicamento.estado || "").toLowerCase();
    if (estado && !estado.startsWith("activ")) return `Este medicamento está ${estado}.`;
    const termino = (medicamento.fecha_termino || "").slice(0, 10);
    if (termino && termino < hoyLocal()) {
        return `El tratamiento terminó el ${termino}. Ya no se administra y Luna no se lo recuerda al residente.`;
    }
    return null;
}

function Medicamentos({ residenteId, regresar }) {

    const [medicamentos, setMedicamentos] = useState([]);
    const [medicamentoConfirmar, setMedicamentoConfirmar] = useState(null);
    const [mensaje, setMensaje] = useState("");
    const [cargando, setCargando] = useState(true);

    const [estados, setEstados] = useState({});
    const [observaciones, setObservaciones] = useState({});
    const [guardando, setGuardando] = useState({});
    // resultado de la ultima administracion de cada medicamento, con su boton "Deshacer"
    const [avisos, setAvisos] = useState({});

    const [proximasTomas, setProximasTomas] = useState({});

    useEffect(() => {obtenerMedicamentos();}, [residenteId]);

    async function obtenerMedicamentos() {

        try {

            const usuario = auth.currentUser;

            if (!usuario) {
                setMensaje("No hay una sesión iniciada.");
                setCargando(false);
                return;
            }

            const token = await usuario.getIdToken();

            const respuesta = await fetch(
                `${API}/residentes/${residenteId}/medicamentos`,
                {
                    method: "GET",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(datos.detail || "Error al obtener los medicamentos.");
            }

            setMedicamentos(datos);

            // la proxima toma de cada medicamento ya viene en la lista
            setProximasTomas(Object.fromEntries(
                datos.filter((medicamento) => medicamento.proxima_toma)
                    .map((medicamento) => [medicamento.id, medicamento.proxima_toma])
            ));

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        } finally {
            setCargando(false);
        }
    }

    async function registrarAdministracion(medicamento) {
    try {
        const usuario = auth.currentUser;
        if (!usuario) {
            setMensaje("No hay una sesión iniciada.");
            return;
        }

        const token = await usuario.getIdToken();

        setGuardando((anterior) => ({ ...anterior,[medicamento.id]: true}));

        const estado = estados[medicamento.id] || "Administrado";
        const observacion = observaciones[medicamento.id] || "";

        const respuesta = await fetch(
            `${API}/residentes/${residenteId}/administracion-medicamentos`,
            {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    medicamento_id: medicamento.id,
                    estado: estado,
                    observaciones: observacion
                })
            }
        );

        const datos = await respuesta.json();

        if (!respuesta.ok) {
            throw new Error(datos.detail || "Error al registrar la administración."
            );
        }

        setProximasTomas((anterior) => ({...anterior,[medicamento.id]: datos.proxima_toma}));
        setObservaciones((anterior) => ({...anterior,[medicamento.id]: ""}));
        mostrarAviso(medicamento.id, {
            tipo: "exito",
            texto: `${estado} registrado.`,
            accion: {
                texto: "Deshacer",
                alPulsar: () => deshacer(medicamento.id, datos.administracion_id, { estado, observacion }),
            },
        });

    } catch (error) {
        console.error(error);
        mostrarAviso(medicamento.id, { tipo: "error", texto: error.message });
    } finally {
        setGuardando((anterior) => ({...anterior,[medicamento.id]: false}));
    }
}

    function mostrarAviso(medicamentoId, aviso) {
        setAvisos((anteriores) => ({ ...anteriores, [medicamentoId]: aviso }));
    }

    async function deshacer(medicamentoId, administracionId, { estado, observacion }) {
        try {
            const datos = await deshacerRegistro(residenteId, "administracion", administracionId);
            setProximasTomas((anterior) => ({ ...anterior, [medicamentoId]: datos.proxima_toma }));
            setEstados((anteriores) => ({ ...anteriores, [medicamentoId]: estado }));
            setObservaciones((anteriores) => ({ ...anteriores, [medicamentoId]: observacion }));
            mostrarAviso(medicamentoId, { tipo: "info", texto: "Se deshizo el registro de esta administración." });
        } catch (error) {
            mostrarAviso(medicamentoId, { tipo: "error", texto: error.message });
        }
    }

    const activos = medicamentos.filter((medicamento) => !motivoInactivo(medicamento));
    const terminados = medicamentos.filter((medicamento) => motivoInactivo(medicamento));

    return (
        <Pagina
            titulo="💊 Medicamentos"
            ancho="max-w-4xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <div className="flex flex-col gap-6">
                {cargando && (
                    <p className="text-lg text-contenedor/70">Cargando medicamentos...</p>
                )}
                {mensaje && <Aviso tipo="error">{mensaje}</Aviso>}

                {!cargando && !mensaje && activos.length === 0 && (
                    <p className="text-lg text-contenedor/70">Este residente no tiene medicamentos activos.</p>
                )}

                {activos.map((medicamento, index) => (
                    <Tarjeta
                        key={medicamento.id}
                        titulo={medicamento.nombre}
                        icono="reloj"
                        retraso={Math.min(index, 6) * 70}
                    >

                        <Rejilla className="md:grid-cols-3">
                            <Dato etiqueta="Dosis">{medicamento.dosis}</Dato>
                            <Dato etiqueta="Vía">{medicamento.via}</Dato>
                            <Dato etiqueta="Frecuencia">{medicamento.frecuencia}</Dato>
                            <Dato etiqueta="Fecha de inicio">{medicamento.fecha_inicio}</Dato>
                            <Dato etiqueta="Fecha de término">{medicamento.fecha_termino || "Sin fecha de término"}</Dato>
                            <Dato etiqueta="Estado">{medicamento.estado}</Dato>
                        </Rejilla>

                        <div className="mt-5">
                            <Dato etiqueta="Indicaciones">{medicamento.indicaciones}</Dato>
                        </div>

                        {proximasTomas[medicamento.id] && (
                            <p className="mt-6 rounded-xl bg-fondo/10 px-4 py-3 text-lg">
                                <span className="text-fondo/70">Próxima toma: </span>
                                <strong>{new Date(proximasTomas[medicamento.id]).toLocaleString("es-MX")}</strong>
                            </p>
                        )}

                        <div className="mt-6 flex flex-col gap-5 border-t border-fondo/15 pt-6">
                            <Selector
                                etiqueta="Estado de administración"
                                value={estados[medicamento.id] || "Administrado"}
                                onChange={(e) =>
                                    setEstados({...estados,[medicamento.id]: e.target.value})}>
                                <option value="Administrado">Administrado</option>
                                <option value="No administrado">No administrado</option>
                            </Selector>

                            <AreaTexto
                                etiqueta="Observaciones"
                                value={observaciones[medicamento.id] || ""}
                                onChange={(e) =>
                                    setObservaciones({...observaciones,[medicamento.id]: e.target.value})
                                }
                                placeholder="Escribe alguna observación..."
                                rows="3"
                            />

                            <Aviso {...avisos[medicamento.id]} />

                            <Boton
                                onClick={() => {
                                    mostrarAviso(medicamento.id, null);
                                    setMedicamentoConfirmar(medicamento);
                                }}
                                disabled={guardando[medicamento.id]}
                            >
                                {guardando[medicamento.id] ? "Guardando..." : "Registrar administración"}
                            </Boton>
                        </div>
                    </Tarjeta>
                ))}

                {/* historial: ya no se administran y Luna tampoco los recuerda */}
                {terminados.length > 0 && (
                    <h2 className="mt-4 font-titulo text-2xl font-bold text-contenedor">Tratamientos terminados</h2>
                )}
                {terminados.map((medicamento) => (
                    <Tarjeta key={medicamento.id} titulo={medicamento.nombre} icono="reloj" className="opacity-80">
                        <Rejilla className="md:grid-cols-3">
                            <Dato etiqueta="Dosis">{medicamento.dosis}</Dato>
                            <Dato etiqueta="Frecuencia">{medicamento.frecuencia}</Dato>
                            <Dato etiqueta="Fecha de término">{medicamento.fecha_termino || "Sin fecha de término"}</Dato>
                        </Rejilla>
                        <p role="status" className="mt-6 rounded-xl bg-amber-400 px-4 py-3 text-lg font-semibold text-contenedor">
                            ⚠ {motivoInactivo(medicamento)}
                        </p>
                    </Tarjeta>
                ))}
            </div>

            {medicamentoConfirmar && (
                <Confirmacion
                    titulo="Confirmar administración"
                    descripcion="Revisa la información antes de registrarla."
                    pregunta="¿Confirmas este registro?"
                    guardando={guardando[medicamentoConfirmar.id]}
                    alCancelar={() => setMedicamentoConfirmar(null)}
                    alConfirmar={async () => {
                        await registrarAdministracion(medicamentoConfirmar);
                        setMedicamentoConfirmar(null);
                    }}
                >
                    <DatoResumen etiqueta="Medicamento" valor={medicamentoConfirmar.nombre} />
                    <DatoResumen etiqueta="Dosis" valor={medicamentoConfirmar.dosis} />
                    <DatoResumen etiqueta="Estado" valor={estados[medicamentoConfirmar.id] || "Administrado"} ancho />
                    <DatoResumen
                        etiqueta="Observaciones"
                        valor={(observaciones[medicamentoConfirmar.id] || "").trim() || "Sin observaciones"}
                        ancho
                    />
                </Confirmacion>
            )}
        </Pagina>
    );
}

export default Medicamentos;
