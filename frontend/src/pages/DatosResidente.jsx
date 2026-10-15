import { useEffect, useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, Bloque, Dato, Pagina, Rejilla, Tarjeta } from "../components/ui";
import { API } from "../config";


function DatosResidente({ residenteId, regresar }) {

    const [residente, setResidente] = useState(null);
    const [fecha, setFecha] = useState(new Date().toISOString().split("T")[0]);

    const [resumen, setResumen] = useState(null);
    const [mensaje, setMensaje] = useState("");
    const [cargando, setCargando] = useState(true);

    useEffect(() => {obtenerDatosResidente();}, [residenteId]);


    useEffect(() => {
        if (residenteId && fecha) {
            obtenerResumen();
        }
    }, [residenteId, fecha]);

    async function obtenerDatosResidente() {

        try {
            const usuario = auth.currentUser;

            if (!usuario) {
                setMensaje("No hay una sesión iniciada.");
                return;
            }

            const token = await usuario.getIdToken();

            const respuesta = await fetch(
                `${API}/residentes/${residenteId}`,
                {
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    datos.detail || "Error al obtener los datos."
                );
            }

            setResidente(datos);

        } catch (error) {

            console.error(error);
            setMensaje(error.message);
        }
    }

    async function obtenerResumen() {

        try {

            setCargando(true);

            const usuario = auth.currentUser;

            if (!usuario) {
                setMensaje("No hay una sesión iniciada.");
                return;
            }

            const token = await usuario.getIdToken();

            const respuesta = await fetch(
                `${API}/residentes/${residenteId}/resumen-diario/${fecha}`,
                {
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    datos.detail || "Error al obtener el resumen."
                );
            }

            setResumen(datos);

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
        } finally {
            setCargando(false);
        }
    }

    if (!residente) {
        return (
            <Pagina ancho="max-w-4xl" accion={{ texto: "Regresar", alPulsar: regresar }}>
                {mensaje && <Aviso tipo="error">{mensaje}</Aviso>}
                {!mensaje && <p className="text-lg text-contenedor/70">Cargando datos del residente...</p>}
            </Pagina>
        );
    }

    function calcularEdad(fecha_nacimiento){
        const nacimiento=new Date(fecha_nacimiento);
        const hoy=new Date();

        let edad=hoy.getFullYear()-nacimiento.getFullYear();
        const mes=hoy.getMonth()-nacimiento.getMonth();
        if ( mes < 0 || (mes === 0 && hoy.getDate() < nacimiento.getDate())) {
            edad--;
        }
        return edad;
    }

    const sinRegistros = (texto) => <p className="text-lg text-fondo/70">{texto}</p>;

    return (
        <Pagina
            titulo={`${residente.nombre} ${residente.apellidos}`}
            subtitulo="Datos del residente"
            ancho="max-w-4xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <div className="flex flex-col gap-6">

                {/* DATOS GENERALES */}
                <Tarjeta titulo="📋 Datos generales" icono="persona">
                    <Rejilla className="md:grid-cols-3">
                        <Dato etiqueta="Nombre">{residente.nombre}</Dato>
                        <Dato etiqueta="Apellidos">{residente.apellidos}</Dato>
                        <Dato etiqueta="Edad">{calcularEdad(residente.fecha_nacimiento)} años</Dato>
                        <Dato etiqueta="Fecha de nacimiento">{residente.fecha_nacimiento}</Dato>
                        <Dato etiqueta="Tipo de sangre">{residente.tipo_sangre}</Dato>
                        <Dato etiqueta="Enfermedad">{residente.enfermedad}</Dato>
                    </Rejilla>
                </Tarjeta>

                {/* FECHA */}
                <div className="max-w-xs text-contenedor">
                    <label className="block">
                        <span className="text-base font-medium text-contenedor/70">Información del día</span>
                        <input
                            type="date"
                            value={fecha}
                            onChange={(e) => setFecha(e.target.value)}
                            className="mt-2 block w-full rounded-xl border-2 border-contenedor/25 bg-transparent px-4 py-3 text-lg focus:border-accion focus:outline-none"
                        />
                    </label>
                </div>

                {mensaje && <Aviso tipo="error">{mensaje}</Aviso>}
                {cargando && (<p className="text-lg text-contenedor/70">Cargando información del día...</p>)}

                {resumen && !cargando && (
                    <>
                        {/* SALUD */}
                        <Tarjeta titulo="❤️ Datos de salud" icono="corazon" retraso={100}>
                            {resumen.salud.length === 0 ? (
                                sinRegistros("No hay datos de salud registrados para este día.")
                            ) : (
                                <div className="flex flex-col gap-4">
                                    {resumen.salud.map((registro, index) => (
                                        <Bloque key={registro.id} retraso={Math.min(index, 6) * 60}>
                                            <Rejilla className="md:grid-cols-3">
                                                <Dato etiqueta="Frecuencia cardiaca">{registro.frecuencia_cardiaca}</Dato>
                                                <Dato etiqueta="Frecuencia respiratoria">{registro.frecuencia_respiratoria}</Dato>
                                                <Dato etiqueta="Tensión arterial">{registro.tension_arterial}</Dato>
                                                <Dato etiqueta="Saturación de oxígeno">{registro.saturacion_oxigeno}</Dato>
                                                <Dato etiqueta="Temperatura">{registro.temperatura}</Dato>
                                                <Dato etiqueta="Glucosa">{registro.glucosa}</Dato>
                                            </Rejilla>
                                            {registro.comentarios && (
                                                <div className="mt-5">
                                                    <Dato etiqueta="Comentarios">{registro.comentarios}</Dato>
                                                </div>
                                            )}
                                        </Bloque>
                                    ))}
                                </div>
                            )}
                        </Tarjeta>

                        {/* COMIDAS */}
                        <Tarjeta titulo="🍽️ Comidas" retraso={200}>
                            {resumen.comidas.length === 0 ? (
                                sinRegistros("No hay comidas registradas para este día.")
                            ) : (
                                <div className="flex flex-col gap-4">
                                    {resumen.comidas.map((comida, index) => (
                                        <Bloque key={comida.id} retraso={Math.min(index, 6) * 60}>
                                            <Rejilla className="md:grid-cols-3">
                                                <Dato etiqueta="Desayuno">{comida.desayuno}</Dato>
                                                <Dato etiqueta="Colación 1">{comida.colacion1}</Dato>
                                                <Dato etiqueta="Comida">{comida.comida}</Dato>
                                                <Dato etiqueta="Colación 2">{comida.colacion2}</Dato>
                                                <Dato etiqueta="Cena">{comida.cena}</Dato>
                                                <Dato etiqueta="Ingreso líquido">{comida.ingreso_liquido_turno}</Dato>
                                                <Dato etiqueta="Ingreso Ensure">{comida.ingreso_ensure_turno}</Dato>
                                            </Rejilla>
                                        </Bloque>
                                    ))}
                                </div>
                            )}
                        </Tarjeta>

                        {/* EGRESOS */}
                        <Tarjeta titulo="🚽 Egresos" retraso={300}>
                            {resumen.egresos.length === 0 ? (
                                sinRegistros("No hay egresos registrados para este día.")
                            ) : (
                                <div className="flex flex-col gap-4">
                                    {resumen.egresos.map((egreso, index) => (
                                        <Bloque key={egreso.id} retraso={Math.min(index, 6) * 60}>
                                            <Rejilla className="md:grid-cols-3">
                                                <Dato etiqueta="Orina">{egreso.orina}</Dato>
                                                <Dato etiqueta="Heces">{egreso.heces}</Dato>
                                                <Dato etiqueta="Vómito">{egreso.vomito}</Dato>
                                            </Rejilla>
                                        </Bloque>
                                    ))}
                                </div>
                            )}
                        </Tarjeta>

                        {/* MEDICAMENTOS */}
                        <Tarjeta titulo="💊 Medicamentos administrados" icono="reloj" retraso={400}>
                            {resumen.medicamentos.length === 0 ? (
                                sinRegistros("No hay medicamentos administrados para este día.")
                            ) : (
                                <div className="flex flex-col gap-4">
                                    {resumen.medicamentos.map((medicamento, index) => (
                                        <Bloque key={`${medicamento.medicamento_id}-${index}`} retraso={Math.min(index, 6) * 60}>
                                            <Rejilla className="md:grid-cols-3">
                                                <Dato etiqueta="Medicamento">{medicamento.nombre}</Dato>
                                                <Dato etiqueta="Dosis">{medicamento.dosis}</Dato>
                                                <Dato etiqueta="Vía">{medicamento.via}</Dato>
                                                <Dato etiqueta="Hora">
                                                    {new Date(medicamento.fecha_hora).toLocaleTimeString("es-MX")}
                                                </Dato>
                                                <Dato etiqueta="Estado">{medicamento.estado}</Dato>
                                                <Dato etiqueta="Observaciones">
                                                    {medicamento.observaciones || "Sin observaciones"}
                                                </Dato>
                                            </Rejilla>
                                        </Bloque>
                                    ))}
                                </div>
                            )}
                        </Tarjeta>
                    </>
                )}
            </div>
        </Pagina>
    );
}

export default DatosResidente;
