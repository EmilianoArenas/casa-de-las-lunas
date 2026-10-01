import { useState } from "react";
import { auth } from "../firebase/config";
import { Boton, Icono, Pagina, Tarjeta } from "../components/ui";
import { API } from "../config";

function Reportes({ regresar }) {

    const [nombrePaciente, setNombrePaciente] = useState("");
    const [fechaInicio, setFechaInicio] = useState("");
    const [fechaFin, setFechaFin] = useState("");
    const [mensaje, setMensaje] = useState("");
    const [generando, setGenerando] = useState(false);

    async function generarReporte() {

        if (!nombrePaciente || !fechaInicio || !fechaFin) {
            setMensaje(
                "Completa el nombre del paciente y las fechas."
            );
            return;
        }

        if (fechaInicio > fechaFin) {
            setMensaje(
                "La fecha inicial no puede ser posterior a la fecha final."
            );
            return;
        }

        setGenerando(true);
        setMensaje("Generando reporte...");
        try {

            const usuario = auth.currentUser;
            if (!usuario) {
                throw new Error("No hay una sesión iniciada.");
            }
            const token = await usuario.getIdToken();

            const respuesta = await fetch(
                `${API}/reportes/generar?nombre_paciente=${encodeURIComponent(nombrePaciente)}&fecha_inicio=${fechaInicio}&fecha_fin=${fechaFin}`,
                {
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            if (!respuesta.ok) {

                const error = await respuesta.json();

                throw new Error(
                    error.detail ||
                    "Error al generar el reporte."
                );
            }

            const blob = await respuesta.blob();

            const url = window.URL.createObjectURL(blob);

            const enlace = document.createElement("a");

            enlace.href = url;

            enlace.download =
                fechaInicio === fechaFin
                    ? `reporte_${nombrePaciente}_${fechaInicio}.pdf`
                    : `reportes_${nombrePaciente}_${fechaInicio}_${fechaFin}.zip`;

            document.body.appendChild(enlace);

            enlace.click();

            enlace.remove();

            window.URL.revokeObjectURL(url);

            setMensaje(
                "Reporte generado correctamente."
            );

        } catch (error) {
            console.error(error);
            setMensaje(error.message);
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

                <div className="flex flex-col gap-6">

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


                    {/* FORMULARIO */}

                    <div className="flex flex-col gap-5">

                        {/* PACIENTE */}

                        <div className="flex flex-col gap-2">

                            <label className="font-semibold">
                                Nombre del paciente
                            </label>

                            <input
                                type="text"
                                value={nombrePaciente}
                                onChange={(e) =>
                                    setNombrePaciente(e.target.value)
                                }
                                placeholder="Ejemplo: Maria Navarro"
                                className="w-full rounded-xl border border-fondo/20 bg-white px-4 py-3 text-base  text-gray-800 placeholder:text-gray-500  outline-none transition focus:border-fondo/50 focus:ring-2 focus:ring-fondo/10"
                            />

                        </div>


                        {/* FECHAS */}

                        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">

                            <div className="flex flex-col gap-2">

                                <label className="font-semibold">
                                    Fecha inicial
                                </label>

                                <input
                                    type="date"
                                    value={fechaInicio}
                                    onChange={(e) =>
                                        setFechaInicio(e.target.value)
                                    }
                                    className="w-full rounded-xl border border-fondo/20 bg-white px-4 py-3  text-gray-800 placeholder:text-gray-500  text-base outline-none transition focus:border-fondo/50 focus:ring-2 focus:ring-fondo/10"
                                />

                            </div>


                            <div className="flex flex-col gap-2">

                                <label className="font-semibold">
                                    Fecha final
                                </label>

                                <input
                                    type="date"
                                    value={fechaFin}
                                    onChange={(e) =>
                                        setFechaFin(e.target.value)
                                    }
                                    className="w-full rounded-xl border border-fondo/20 bg-white px-4 py-3 text  text-gray-800 placeholder:text-gray-500 -base outline-none transition focus:border-fondo/50 focus:ring-2 focus:ring-fondo/10"
                                />

                            </div>

                        </div>


                        {/* INFORMACIÓN */}

                        <div className="rounded-xl border border-fondo/10 bg-fondo/5 p-4">

                            <p className="text-sm text-fondo/70">
                                Si seleccionas un solo día, se descargará
                                un archivo PDF. Si seleccionas un periodo
                                de varios días, se generará un archivo ZIP
                                con un PDF por cada día.
                            </p>

                        </div>


                        {/* MENSAJE */}

                        {mensaje && (

                            <div className="rounded-xl border border-fondo/10 bg-fondo/5 p-4">
                                <p className="text-fondo/80">{mensaje}</p>
                            </div>

                        )}
                        {/* BOTÓN */}
                        <div className="flex justify-end">
                            <Boton
                                onClick={generarReporte}disabled={generando}>
                                <Icono
                                    nombre="documento"
                                    className="h-5 w-5"
                                />

                                {generando
                                    ? "Generando...": "Generar reporte"
                                }

                            </Boton>
                        </div>
                    </div>
                </div>
            </Tarjeta>
        </Pagina>
    );
}
export default Reportes;