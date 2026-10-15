import { useEffect, useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Icono, Pagina, Rejilla, Selector, Tarjeta } from "../components/ui";
import { API } from "../config";
import { descargarReporte } from "../servicios/reportes";

function hoyLocal() {
    const hoy = new Date();
    hoy.setMinutes(hoy.getMinutes() - hoy.getTimezoneOffset());
    return hoy.toISOString().slice(0, 10);
}

function Reportes({ regresar }) {

    const [residentes, setResidentes] = useState([]);
    const [residenteId, setResidenteId] = useState("");
    const [fechaInicio, setFechaInicio] = useState("");
    const [fechaFin, setFechaFin] = useState("");
    const [aviso, setAviso] = useState(null);
    const [generando, setGenerando] = useState(false);

    // se elige al residente de una lista: escribir el nombre exacto de memoria fallaba con un acento
    useEffect(() => {
        (async () => {
            try {
                const usuario = auth.currentUser;
                if (!usuario) throw new Error("No hay una sesión iniciada.");
                const respuesta = await fetch(`${API}/residentes`, {
                    headers: { Authorization: `Bearer ${await usuario.getIdToken()}` },
                });
                const datos = await respuesta.json();
                if (!respuesta.ok) throw new Error(datos.detail || "No se pudo cargar la lista de residentes.");
                setResidentes(datos.sort((a, b) => `${a.nombre} ${a.apellidos}`.localeCompare(`${b.nombre} ${b.apellidos}`)));
            } catch (error) {
                console.error(error);
                setAviso({ tipo: "error", texto: error.message });
            }
        })();
    }, []);

    async function generarReporte(e) {
        e.preventDefault();

        if (fechaInicio > fechaFin) {
            setAviso({ tipo: "error", texto: "La fecha inicial no puede ser posterior a la fecha final." });
            return;
        }

        const residente = residentes.find((r) => r.id === residenteId);
        const nombre = `${residente.nombre} ${residente.apellidos}`.trim();

        setGenerando(true);
        setAviso({ tipo: "info", texto: "Generando reporte..." });
        try {

            await descargarReporte({ nombre, fechaInicio, fechaFin, residenteId });

            setAviso({ tipo: "exito", texto: `Reporte de ${nombre} generado correctamente.` });

        } catch (error) {
            console.error(error);
            setAviso({ tipo: "error", texto: error.message });
        } finally {
            setGenerando(false);
        }
    }

    return (
        <Pagina
            titulo="Reportes"
            subtitulo="Genera reportes diarios de los residentes."
            ancho="max-w-3xl"
            accion={{texto: "Regresar",alPulsar: regresar}}
        >

            <Tarjeta>

                <form onSubmit={generarReporte} className="flex flex-col gap-6">

                    {/* ENCABEZADO */}

                    <div className="flex items-center gap-5">
                        <Icono
                            nombre="documento"
                            className="h-10 w-10 shrink-0 text-fondo/70"
                        />

                        <div>

                            <h2 className="font-titulo text-2xl font-bold">
                                Generar reporte
                            </h2>
                            <p className="mt-1 text-lg text-fondo/70">
                                Selecciona el residente y el periodo
                                que deseas consultar.
                            </p>

                        </div>

                    </div>

                    <Selector
                        etiqueta="Residente"
                        value={residenteId}
                        onChange={(e) => setResidenteId(e.target.value)}
                        required
                    >
                        <option value="">Selecciona un residente</option>
                        {residentes.map((residente) => (
                            <option key={residente.id} value={residente.id}>
                                {residente.nombre} {residente.apellidos}
                            </option>
                        ))}
                    </Selector>

                    <Rejilla>
                        <Campo
                            etiqueta="Fecha inicial"
                            type="date"
                            max={hoyLocal()}
                            value={fechaInicio}
                            onChange={(e) => setFechaInicio(e.target.value)}
                            required
                        />

                        <Campo
                            etiqueta="Fecha final"
                            type="date"
                            min={fechaInicio || undefined}
                            max={hoyLocal()}
                            value={fechaFin}
                            onChange={(e) => setFechaFin(e.target.value)}
                            required
                        />
                    </Rejilla>

                    {/* INFORMACIÓN */}

                    <div className="rounded-xl border border-fondo/10 bg-fondo/5 p-4">

                        <p className="text-sm text-fondo/70">
                            Si seleccionas un solo día, se descargará
                            un archivo PDF. Si seleccionas un periodo
                            de varios días, se generará un archivo ZIP
                            con un PDF por cada día.
                        </p>

                    </div>

                    <Aviso {...aviso} />

                    {/* BOTÓN */}
                    <div className="flex justify-end">
                        <Boton type="submit" disabled={generando}>
                            <Icono
                                nombre="documento"
                                className="h-5 w-5"
                            />

                            {generando
                                ? "Generando...": "Generar reporte"
                            }

                        </Boton>
                    </div>
                </form>
            </Tarjeta>
        </Pagina>
    );
}

export default Reportes;
