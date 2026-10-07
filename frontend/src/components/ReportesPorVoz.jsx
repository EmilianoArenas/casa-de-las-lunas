import { useEffect, useRef, useState } from "react";
import { Boton, Icono, Tarjeta } from "./ui";
import { quitarPalabraClave, useReconocimientoVoz } from "../hooks/useReconocimientoVoz";
import { descargarReporte, interpretarPedido } from "../servicios/reportes";
import { reproducirDictado } from "../servicios/vozLuna";

// veces que Luna pregunta lo que falta (residente o fechas) antes de rendirse
const MAX_PREGUNTAS = 3;
const ESPERA_TRAS_FALLA_MS = 3000;
const CLAVE_ESCUCHA = "reportes-por-voz-escucha";

const TEXTOS_ESTADO = {
    esperando: "Di «Oye Luna, genera un reporte de…»",
    escuchando: "Te escucho…",
    pensando: "Un momento…",
    hablando: "Luna está hablando…",
    inactiva: "Toca el micrófono para pedir un reporte",
};

const pausa = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function leerPreferencia() {
    try {
        return localStorage.getItem(CLAVE_ESCUCHA) !== "no";
    } catch {
        return true;
    }
}

function guardarPreferencia(activa) {
    try {
        localStorage.setItem(CLAVE_ESCUCHA, activa ? "si" : "no");
    } catch {
        // sin almacenamiento solo se pierde la preferencia
    }
}

function ReportesPorVoz() {
    const [escuchaActiva, setEscuchaActiva] = useState(leerPreferencia);
    const [estado, setEstado] = useState("inactiva");
    const [conversacion, setConversacion] = useState([]); // [{ quien: "tu" | "luna", texto }]
    const [falla, setFalla] = useState(null);
    const ocupadoRef = useRef(false);
    const vivoRef = useRef(true);
    const escuchaActivaRef = useRef(escuchaActiva);
    const { escuchar, esperarPalabraClave, detener } = useReconocimientoVoz();

    useEffect(() => {
        vivoRef.current = true;
        return () => {
            vivoRef.current = false;
        };
    }, []);

    // escucha continua de "Oye Luna" mientras el dueño esta en su panel
    useEffect(() => {
        escuchaActivaRef.current = escuchaActiva;
        if (!escuchaActiva) return;
        let vivo = true;

        (async () => {
            // se deja cerrar la escucha anterior (React monta dos veces en desarrollo)
            await pausa(400);
            while (vivo) {
                if (ocupadoRef.current) {
                    await pausa(300);
                    continue;
                }
                setEstado("esperando");
                let despertar = null;
                try {
                    despertar = await esperarPalabraClave();
                    setFalla(null);
                } catch (error) {
                    setFalla(error.message);
                    await pausa(ESPERA_TRAS_FALLA_MS);
                    continue;
                }
                if (vivo && despertar) await atender(despertar.comando);
            }
        })();

        return () => {
            vivo = false;
            detener();
        };
    }, [escuchaActiva]);

    function agregar(quien, texto) {
        setConversacion((anterior) => [...anterior.slice(-5), { quien, texto }]);
    }

    function estadoEnReposo() {
        return escuchaActivaRef.current ? "esperando" : "inactiva";
    }

    async function atender(comando) {
        ocupadoRef.current = true;
        setFalla(null);
        let texto = (comando || "").trim();
        if (texto) agregar("tu", texto);

        try {
            for (let pregunta = 0; vivoRef.current; pregunta++) {
                setEstado("pensando");
                const respuesta = await interpretarPedido(texto);
                agregar("luna", respuesta.mensaje);
                setEstado("hablando");
                await reproducirDictado(respuesta.dictado, respuesta.mensaje);

                if (respuesta.listo) {
                    setEstado("pensando");
                    await descargarReporte({
                        nombre: respuesta.residente.nombre_completo,
                        fechaInicio: respuesta.fecha_inicio,
                        fechaFin: respuesta.fecha_fin,
                        residenteId: respuesta.residente.id,
                    });
                    agregar("luna", "Listo, el reporte se descargó.");
                    return;
                }
                if (pregunta >= MAX_PREGUNTAS) {
                    agregar("luna", "No logré entender el pedido. Puedes usar el formulario de Reportes.");
                    return;
                }

                // lo que conteste se junta con lo anterior: "...de María" + "Navarro"
                setEstado("escuchando");
                const contestado = await escuchar();
                if (!contestado) {
                    if (contestado === "") agregar("luna", "No te escuché. Puedes intentarlo de nuevo.");
                    return;
                }
                const limpio = quitarPalabraClave(contestado);
                agregar("tu", limpio);
                texto = `${texto} ${limpio}`.trim();
            }
        } catch (error) {
            console.error(error);
            setFalla(error.message);
        } finally {
            ocupadoRef.current = false;
            if (vivoRef.current) setEstado(estadoEnReposo());
        }
    }

    async function pedirConBoton() {
        if (ocupadoRef.current) return;
        ocupadoRef.current = true;
        detener(); // deja de esperar "Oye Luna"
        await pausa(300);

        setEstado("escuchando");
        let texto = null;
        try {
            texto = await escuchar();
        } catch (error) {
            setFalla(error.message);
        }
        if (!texto) {
            ocupadoRef.current = false;
            setEstado(estadoEnReposo());
            return;
        }
        await atender(quitarPalabraClave(texto));
    }

    function alternarEscucha() {
        const activar = !escuchaActiva;
        guardarPreferencia(activar);
        setEscuchaActiva(activar);
        if (!activar && !ocupadoRef.current) setEstado("inactiva");
    }

    const activo = ["escuchando", "pensando", "hablando"].includes(estado);

    return (
        <Tarjeta>
            <div className="flex flex-col gap-5">
                <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
                    <div className="flex items-center gap-5">
                        <Icono nombre="microfono" className="h-10 w-10 shrink-0 text-fondo/70" />
                        <div>
                            <h2 className="font-titulo text-2xl font-bold">🎙️ Reportes por voz</h2>
                            <p role="status" aria-live="polite" className="mt-1 flex items-center gap-2 text-lg text-fondo/70">
                                <span
                                    className={`inline-block h-2.5 w-2.5 rounded-full ${
                                        activo ? "animate-pulse bg-accion" : estado === "esperando" ? "bg-emerald-400" : "bg-fondo/30"
                                    }`}
                                />
                                {TEXTOS_ESTADO[estado]}
                            </p>
                        </div>
                    </div>

                    <Boton onClick={pedirConBoton} disabled={activo} className="shrink-0">
                        <Icono nombre="microfono" className="h-5 w-5" />
                        {estado === "escuchando" ? "Escuchando…" : "Pedir por voz"}
                    </Boton>
                </div>

                <p className="text-base text-fondo/60">
                    Ejemplos: «Oye Luna, genera un reporte de María López del 1 al 7 de octubre» ·
                    «…de José de ayer» · «…de Dolores de la semana pasada»
                </p>

                {conversacion.length > 0 && (
                    <ul className="flex flex-col gap-2 rounded-xl bg-fondo/5 p-4">
                        {conversacion.map((linea, i) => (
                            <li key={i} className="text-lg">
                                <span className="font-semibold">{linea.quien === "tu" ? "Tú: " : "Luna: "}</span>
                                {linea.texto}
                            </li>
                        ))}
                    </ul>
                )}

                {falla && (
                    <p role="alert" className="rounded-xl bg-fondo/10 px-4 py-3 text-lg">
                        {falla}
                    </p>
                )}

                <div>
                    <Boton variante="contorno" onClick={alternarEscucha} className="px-4! py-2! text-base!">
                        {escuchaActiva ? "Desactivar «Oye Luna»" : "Activar «Oye Luna»"}
                    </Boton>
                </div>
            </div>
        </Tarjeta>
    );
}

export default ReportesPorVoz;
