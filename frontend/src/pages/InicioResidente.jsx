import { useEffect, useRef, useState } from "react";
import { Icono } from "../components/ui";
import { quitarPalabraClave, useReconocimientoVoz } from "../hooks/useReconocimientoVoz";
import logo from "../assets/logo.png";
import { API } from "../config";
import { hablarConNavegador, recorrerDictado } from "../servicios/vozLuna";


const MENSAJES_ESTADO = {
    normal: "Hoy estás muy fuerte",
    atencion: "Tu enfermero está pendiente de ti",
    sin_datos: "Todavía no se han revisado tus signos de hoy",
};

const AUDIO_SILENCIO = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";
const REGRESAR_A_PORTADA_MS = 2 * 60 * 1000;
const MAX_SEGUIMIENTOS = 5;
const MAX_INTENTOS_IDENTIFICAR = 4;
const ESPERA_TRAS_FALLA_MS = 5000;

const FRASES_LUNA = {
    pregunta_inicial: "¿En qué puedo ayudarte?",
    saludo: "Hola, soy Luna. ¿Cómo te llamas?",
    no_escuche: "No te escuché bien. ¿Me lo repites?",
    no_encontrado: "No encontré a nadie con ese nombre. ¿Me dices tu nombre y tu apellido?",
    pide_fecha: "Encontré a más de una persona con ese nombre. ¿Me podrías decir también tu fecha de nacimiento?",
    sigue_ambiguo: "Todavía no sé quién eres. Por favor pide ayuda a tu enfermero.",
    pide_ayuda: "No pude encontrar tu información. Por favor pide ayuda a tu enfermero.",
    recordatorio: "Cuando me necesites, solo di: Oye, Luna.",
    error: "Tuve un problema para buscar tu información. Avisa a tu enfermero.",
};
const SIN_CONEXION = "No hay conexión con el sistema. Avisa a tu enfermero.";
const NOTA_INTERRUMPIR = "Toca la pantalla para interrumpir";
const SESION_EXPIRADA = "Por tu seguridad, necesito que me digas tu nombre otra vez.";

const pausa = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function saludoSegunHora() {
    const hora = new Date().getHours();
    if (hora < 12) return "Buenos días";
    if (hora < 19) return "Buenas tardes";
    return "Buenas noches";
}

function fechaDeHoy() {
    const fecha = new Date().toLocaleDateString("es-MX", {
        weekday: "long",
        day: "numeric",
        month: "long",
    });
    return fecha.charAt(0).toUpperCase() + fecha.slice(1);
}

function Logo({ irALogin, className = "" }) {
    return (
        <div
            onClick={(evento) => {
                evento.stopPropagation();
                irALogin();
            }}
            className={`cursor-pointer touch-manipulation select-none ${className}`}
        >
            <img
                src={logo}
                alt="La Casa de las Lunas Lindavista"
                draggable="false"
                className="h-auto w-full"
            />
        </div>
    );
}

function Tarjeta({ titulo, icono, retraso = 0, className = "", children }) {
    return (
        <section
            style={{ animationDelay: `${retraso}ms` }}
            className={`@container animate-aparecer rounded-3xl bg-contenedor p-[clamp(0.75rem,calc(var(--e)*2.4vh),2.25rem)] text-fondo shadow-xl shadow-contenedor/10 ${className}`}
        >
            <h2 className="mb-[clamp(0.375rem,calc(var(--e)*1.5vh),1.5rem)] flex items-center gap-2.5 text-[clamp(0.95rem,calc(var(--e)*2vh),1.5rem)] font-semibold text-fondo/70">
                <Icono nombre={icono} className="h-[1.3em] w-[1.3em] shrink-0" />
                {titulo}
            </h2>
            {children}
        </section>
    );
}

function Dato({ etiqueta, children }) {
    return (
        <div className="min-w-0">
            <p className="text-[clamp(0.8rem,calc(var(--e)*1.8vh),1.25rem)] text-fondo/70">{etiqueta}</p>
            <p className="break-words text-[clamp(1.1rem,min(8.5cqw,calc(var(--e)*3.4vh)),2.5rem)] font-semibold leading-snug">
                {children}
            </p>
        </div>
    );
}

function IconoMicrofono({ className }) {
    return (
        <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
            className={className}
        >
            <rect x="9" y="2" width="6" height="12" rx="3" fill="currentColor" />
            <path d="M5 11a7 7 0 0 0 14 0" />
            <path d="M12 18v3" />
            <path d="M8.5 21h7" />
        </svg>
    );
}

function IconoAltavoz({ className }) {
    return (
        <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
            className={className}
        >
            <path d="M11 5 6 9H3v6h3l5 4z" fill="currentColor" />
            <path d="M15.5 8.5a5 5 0 0 1 0 7" />
            <path d="M18.5 5.5a9 9 0 0 1 0 13" />
        </svg>
    );
}

const ESTILOS_INDICADOR = {
    dormida: "bg-contenedor/10 text-contenedor/40",
    esperando: "animate-respirar bg-accion text-contenedor shadow-accion/30",
    escuchando: "bg-contenedor text-accion ring-8 ring-accion shadow-contenedor/40",
    pensando: "bg-contenedor text-accion ring-8 ring-accion/40 shadow-contenedor/40",
    hablando: "bg-emerald-500 text-white ring-8 ring-emerald-300 shadow-emerald-500/40",
    alerta: "bg-red-600 text-white ring-8 ring-red-300 shadow-red-600/40",
};
const COLOR_ONDA = { escuchando: "bg-accion", hablando: "bg-emerald-400", alerta: "bg-red-400" };

const TAMANOS_INDICADOR = {
    grande: {
        circulo: "h-36 w-36 sm:h-44 sm:w-44 lg:h-56 lg:w-56 lg:mediano:h-44 lg:mediano:w-44 bajo:h-28 bajo:w-28",
        icono: "h-20 w-20 sm:h-24 sm:w-24 lg:h-28 lg:w-28 lg:mediano:h-24 lg:mediano:w-24 bajo:h-14 bajo:w-14",
        texto: "text-xl sm:text-2xl lg:text-3xl bajo:text-lg",
    },
    normal: {
        circulo: "size-[clamp(3.5rem,calc(var(--e)*12vh),11rem)] bajo:size-16",
        icono: "size-[clamp(2rem,calc(var(--e)*6.5vh),5.5rem)] bajo:size-9",
        texto: "text-[clamp(1rem,calc(var(--e)*2.5vh),2rem)] bajo:text-base",
    },
};

function IndicadorLuna({ estado, texto, nota, grande }) {
    const colorOnda = COLOR_ONDA[estado];
    const tamano = TAMANOS_INDICADOR[grande ? "grande" : "normal"];
    const horizontal = grande ? "" : "bajo:flex-row";

    return (
        <div className={`flex flex-col items-center gap-[clamp(0.5rem,calc(var(--e,1)*2vh),1.25rem)] bajo:gap-4 ${horizontal}`}>
            <div aria-hidden="true" className="relative shrink-0 rounded-full bg-accion/15 p-2.5 sm:p-3 lg:p-4 bajo:p-2">
                {colorOnda && (
                    <>
                        <span className={`absolute inset-0 animate-onda rounded-full ${colorOnda}`} />
                        <span
                            style={{ animationDelay: "1.2s" }}
                            className={`absolute inset-0 animate-onda rounded-full ${colorOnda}`}
                        />
                    </>
                )}
                <div
                    className={`relative flex ${tamano.circulo} items-center justify-center rounded-full shadow-lg transition-all duration-300 ease-out ${ESTILOS_INDICADOR[estado]}`}
                >
                    {estado === "hablando" || estado === "alerta" ? (
                        <IconoAltavoz className={tamano.icono} />
                    ) : (
                        <IconoMicrofono className={`${tamano.icono} ${estado === "pensando" ? "animate-pulse" : ""}`} />
                    )}
                </div>
            </div>
            <div className={`flex flex-col items-center text-center ${grande ? "" : "bajo:items-start bajo:text-left"}`}>
                <p
                    key={texto}
                    role="status"
                    aria-live="polite"
                    className={`animate-suave max-w-xs text-balance font-semibold text-contenedor sm:max-w-md ${tamano.texto}`}
                >
                    {texto}
                </p>
                {nota && (
                    <p className="mt-1 text-[clamp(0.8rem,calc(var(--e,1)*1.8vh),1.375rem)] text-contenedor/60">{nota}</p>
                )}
            </div>
        </div>
    );
}

function AvisoFalla({ falla }) {
    if (!falla) return null;
    return (
        <p
            role="alert"
            className="animate-suave mx-auto max-w-2xl rounded-3xl bg-red-700 px-6 py-4 text-center text-xl font-semibold text-white sm:px-7 sm:py-5 sm:text-2xl lg:text-3xl"
        >
            {falla}
        </p>
    );
}

function calcularEdad(fechaNacimiento) {
    // se leen año, mes y dia tal cual: new Date("1943-05-10") la toma como UTC y en Mexico
    // cae el 9 de mayo, asi que la tarjeta cumplia años un dia antes que Luna (dictado.calcular_edad)
    const [anio, mes, dia] = String(fechaNacimiento).slice(0, 10).split("-").map(Number);
    const hoy = new Date();

    let edad = hoy.getFullYear() - anio;
    const diferenciaMes = hoy.getMonth() + 1 - mes;

    if (diferenciaMes < 0 || (diferenciaMes === 0 && hoy.getDate() < dia)) {
        edad--;
    }
    return edad;
}

function mismoDia(a, b) {
    return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

// el mismo criterio que Luna (dictado.cuando_hablado): hoy solo la hora; mañana u otro dia, dicho;
// una toma que ya paso no se presenta como pendiente
function describirToma(iso) {
    const toma = new Date(iso);
    const ahora = new Date();
    const manana = new Date(ahora);
    manana.setDate(ahora.getDate() + 1);

    const hora = toma.toLocaleTimeString("es-MX", { hour: "numeric", minute: "2-digit" });
    let dia = null;
    if (mismoDia(toma, manana)) dia = "Mañana";
    else if (!mismoDia(toma, ahora)) dia = toma.toLocaleDateString("es-MX", { weekday: "long", day: "numeric", month: "long" });
    return { hora, dia, atrasada: toma < ahora };
}

let portadaYaMostrada = false;

function Portada({ irALogin, indicador, falla, requiereToque, alTocar, alInterrumpir }) {
    const [primeraVez] = useState(() => !portadaYaMostrada);

    useEffect(() => {
        portadaYaMostrada = true;
    }, []);

    function entrada(clases, animacion, retraso = 0) {
        if (!primeraVez) return { className: `${clases} animate-suave` };
        return { className: `${clases} ${animacion}`, style: { animationDelay: `${retraso}ms` } };
    }

    return (
        <main
            onClick={requiereToque ? alTocar : alInterrumpir}
            className={`relative flex min-h-dvh flex-col items-center justify-center overflow-hidden bg-fondo px-4 py-8 sm:px-6 sm:py-10 bajo:py-4 ${
                requiereToque ? "cursor-pointer" : ""
            }`}
        >
            {/* resplandor suave detras del contenido */}
            <div
                aria-hidden="true"
                {...entrada(
                    "pointer-events-none absolute left-1/2 top-1/2 aspect-square w-[min(34rem,120vw)] -translate-x-1/2 -translate-y-1/2 rounded-full bg-accion/35 blur-3xl",
                    "animate-brillo"
                )}
            />

            {/* en pantallas bajas (horizontal) el logo y el saludo van a un lado y Luna al otro */}
            <div className="relative flex w-full max-w-3xl flex-col items-center gap-5 sm:gap-6 lg:gap-8 lg:mediano:gap-5 bajo:max-w-4xl bajo:flex-row bajo:justify-center bajo:gap-10">
                <div className="flex flex-col items-center gap-5 sm:gap-6 lg:gap-8 bajo:gap-3">
                    <div {...entrada("", "animate-revelar")}>
                        <Logo irALogin={irALogin} className="w-44 sm:w-56 lg:w-72 lg:mediano:w-56 bajo:w-36" />
                    </div>

                    <div className="text-center">
                        <p {...entrada("font-titulo text-3xl font-bold text-contenedor sm:text-4xl lg:text-5xl bajo:text-2xl", "animate-entrada", 600)}>
                            {saludoSegunHora()}
                        </p>
                        <p {...entrada("mt-1 text-lg text-contenedor/70 sm:mt-2 sm:text-xl lg:text-2xl bajo:text-base", "animate-entrada", 800)}>
                            {fechaDeHoy()}
                        </p>
                    </div>
                </div>

                <div {...entrada("", "animate-emerger", 1100)}>
                    <IndicadorLuna grande {...indicador} nota={indicador.estado === "hablando" ? NOTA_INTERRUMPIR : null} />
                </div>
            </div>

            {falla && (
                <div className="relative mt-6 w-full sm:mt-8 bajo:mt-3">
                    <AvisoFalla falla={falla} />
                </div>
            )}
        </main>
    );
}

function textoIndicador(estado, conResidente, requiereToque) {
    if (requiereToque) return "Toca la pantalla para despertar a Luna";
    if (estado === "esperando") {
        return conResidente ? "Di «Oye, Luna» y hazme una pregunta" : "Di «Oye, Luna» para empezar";
    }
    if (estado === "escuchando") return "Te escucho...";
    if (estado === "pensando") return "Un momento...";
    if (estado === "hablando") return "Luna está hablando";
    if (estado === "alerta") return "Avisa al personal del asilo";
    return "Despertando a Luna...";
}

function InicioResidente({ irALogin }) {
    const [activada, setActivada] = useState(false);
    const [requiereToque, setRequiereToque] = useState(false);
    const [info, setInfo] = useState(null); // { residente, proxima_medicacion, estado, dictado, sesion_id }
    const [estado, setEstado] = useState("dormida"); // dormida | esperando | escuchando | pensando | hablando
    const [falla, setFalla] = useState(null); // problema con el microfono o el navegador
    const audioRef = useRef(null);
    const infoRef = useRef(null);
    const sesionRef = useRef(null);
    const estadoRef = useRef("dormida");
    const vivoRef = useRef(false);
    const ultimaActividadRef = useRef(0);
    // un toque mientras Luna habla la calla y pasa a escuchar
    const interrumpidaRef = useRef(false);
    const callarRef = useRef(null);
    const { escuchar, esperarPalabraClave, detener } = useReconocimientoVoz();

    useEffect(() => {
        const audio = new Audio(AUDIO_SILENCIO);
        audio
            .play()
            .then(() => {
                audioRef.current = audio;
                setActivada(true);
            })
            .catch(() => setRequiereToque(true));
    }, []);

    function activarConToque() {
        const audio = new Audio(AUDIO_SILENCIO);
        audio.play().catch(() => {});
        audioRef.current = audio;
        setRequiereToque(false);
        setActivada(true);
    }

    useEffect(() => {
        if (!activada) return;
        let vivo = true;
        vivoRef.current = true;

        (async () => {
            while (vivo) {
                cambiarEstado("esperando");
                let despertar;
                try {
                    despertar = await esperarPalabraClave();
                    setFalla(null);
                } catch (error) {
                    setFalla(error.message);
                    await pausa(ESPERA_TRAS_FALLA_MS);
                    continue;
                }
                if (!vivo || !despertar) continue;

                marcarActividad();
                try {
                    if (infoRef.current) await conversar(despertar.comando);
                    else await identificar(despertar.comando);
                } catch (error) {
                    console.error(error);
                }
            }
        })();

        return () => {
            vivo = false;
            vivoRef.current = false;
            detener();
            audioRef.current?.pause();
            window.speechSynthesis?.cancel();
            cerrarSesion();
        };
    }, [activada]);

    useEffect(() => {
        if (!info) return;
        const intervalo = setInterval(() => {
            const inactivo = Date.now() - ultimaActividadRef.current > REGRESAR_A_PORTADA_MS;
            if (inactivo && estadoRef.current === "esperando") volverAPortada();
        }, 5000);
        return () => clearInterval(intervalo);
    }, [info]);

    function cambiarEstado(nuevo) {
        estadoRef.current = nuevo;
        setEstado(nuevo);
    }

    function marcarActividad() {
        ultimaActividadRef.current = Date.now();
    }

    function cerrarSesion() {
        const sesion = sesionRef.current;
        sesionRef.current = null;
        if (sesion) {
            fetch(`${API}/asistente/sesion/${encodeURIComponent(sesion)}`, { method: "DELETE", keepalive: true })
                .catch(() => {});
        }
    }

    function volverAPortada() {
        cerrarSesion();
        infoRef.current = null;
        setInfo(null);
    }

    function decir(url, texto, estadoAlHablar = "hablando") {
        return new Promise((resolve) => {
            if (!vivoRef.current) return resolve();
            cambiarEstado(estadoAlHablar);

            const audio = audioRef.current;
            let terminado = false;
            const fin = () => {
                if (terminado) return;
                terminado = true;
                callarRef.current = null;
                marcarActividad();
                resolve();
            };
            callarRef.current = () => {
                if (audio) {
                    audio.onended = audio.onerror = null;
                    audio.pause();
                }
                window.speechSynthesis?.cancel();
                fin();
            };
            const usarNavegador = () => {
                if (terminado) return;
                if (audio) audio.onended = audio.onerror = null;
                hablarConNavegador(texto, fin);
            };

            if (!url || !audio) return usarNavegador();
            audio.onended = fin;
            audio.onerror = usarNavegador;
            audio.src = url;
            audio.play().catch(usarNavegador);
        });
    }

    function decirFrase(clave) {
        interrumpidaRef.current = false;
        return decir(`${API}/asistente/audio/${clave}`, FRASES_LUNA[clave]);
    }

    function interrumpir() {
        // un aviso de emergencia se escucha completo
        if (estadoRef.current !== "hablando" || !callarRef.current) return;
        interrumpidaRef.current = true;
        callarRef.current();
    }

    // el backend sintetiza las frases en segundo plano: la primera suena sin esperar a las demas
    // y la siguiente se descarga mientras suena la actual
    function decirDictado(dictado, estadoAlHablar = "hablando", sigue = () => true) {
        interrumpidaRef.current = false;
        return recorrerDictado(
            dictado,
            (url, frase) => decir(url, frase, estadoAlHablar),
            () => vivoRef.current && sigue() && !interrumpidaRef.current
        );
    }

    async function escucharFrase() {
        if (!vivoRef.current) return null;
        cambiarEstado("escuchando");
        try {
            const texto = await escuchar();
            if (texto === null) return null;
            marcarActividad();
            return quitarPalabraClave(texto);
        } catch (error) {
            setFalla(error.message);
            return "";
        }
    }

    async function preguntarYEscuchar(clave) {
        await decirFrase(clave);
        return escucharFrase();
    }

    async function buscarResidente(nombre, fecha) {
        const parametros = new URLSearchParams({ nombre });
        if (fecha) parametros.set("fecha_nacimiento", fecha);
        try {
            const respuesta = await fetch(`${API}/portada/buscar?${parametros}`);
            return { ok: respuesta.ok, status: respuesta.status, datos: await respuesta.json() };
        } catch (error) {
            console.error(error);
            return { ok: false, status: 0, datos: null };
        }
    }

    async function identificar(comando) {
        let nombre = comando || (await preguntarYEscuchar("saludo"));
        let fecha = null;

        for (let intento = 0; intento < MAX_INTENTOS_IDENTIFICAR; intento++) {
            if (nombre === null || !vivoRef.current) return;
            if (!nombre.trim()) {
                nombre = await preguntarYEscuchar("no_escuche");
                continue;
            }

            cambiarEstado("pensando");
            const { ok, status, datos } = await buscarResidente(nombre, fecha);

            if (ok) return bienvenida(datos);
            if (datos?.requiere === "fecha_nacimiento") {
                fecha = await preguntarYEscuchar("pide_fecha");
                if (fecha === null) return;
            } else if (status === 404) {
                fecha = null;
                nombre = await preguntarYEscuchar("no_encontrado");
            } else {
                await decirFrase(status === 409 ? "sigue_ambiguo" : "error");
                return;
            }
        }
        await decirFrase("pide_ayuda");
    }

    async function bienvenida(datos) {
        sesionRef.current = datos.sesion_id ?? null;
        infoRef.current = datos;
        setInfo(datos);

        await decirDictado(datos.dictado, "hablando", () => infoRef.current === datos);

        if (sesionRef.current && infoRef.current === datos) {
            if (interrumpidaRef.current) await conversar(await escucharFrase());
            else await conversar("");
        }
    }

    async function enviarPregunta(texto) {
        if (!sesionRef.current) return { texto: SESION_EXPIRADA, dictado: null, sesion_activa: false };
        try {
            const respuesta = await fetch(`${API}/asistente/preguntar`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ sesion_id: sesionRef.current, texto }),
            });
            if (!respuesta.ok) throw new Error(`HTTP ${respuesta.status}`);
            return await respuesta.json();
        } catch (error) {
            console.error(error);
            return { texto: SIN_CONEXION, dictado: null, sesion_activa: true };
        }
    }

    async function conversar(comando) {
        let pregunta = comando || (await preguntarYEscuchar("pregunta_inicial"));
        if (pregunta === "") {
            await decirFrase("recordatorio");
            return;
        }

        for (let turno = 0; pregunta && turno < MAX_SEGUIMIENTOS; turno++) {
            cambiarEstado("pensando");
            const datos = await enviarPregunta(pregunta);
            if (!vivoRef.current) return;
            // cada respuesta trae la medicacion y el estado actuales: la pantalla dice lo mismo que Luna
            if (datos.tarjetas && infoRef.current) {
                infoRef.current = { ...infoRef.current, ...datos.tarjetas };
                setInfo(infoRef.current);
            }

            const estadoAlHablar = datos.alerta ? "alerta" : "hablando";
            if (datos.dictado) {
                await decirDictado(datos.dictado, estadoAlHablar);
            } else {
                // sin dictado (sin conexion o fallo de voz): la voz del navegador dice el texto
                await decir(null, datos.texto, estadoAlHablar);
            }

            if (datos.sesion_activa === false) {
                if (datos.intencion === "CHANGE_RESIDENT") {
                    // otra persona se presento: se cierra la sesion anterior y se le identifica
                    volverAPortada();
                    return identificar(pregunta);
                }
                // despedida o sesion vencida: el siguiente residente empieza desde la portada
                volverAPortada();
                return;
            }
            // "no, nada": la sesion sigue abierta, pero Luna espera al siguiente "Oye, Luna"
            if (datos.seguir_escuchando === false) return;
            pregunta = await escucharFrase();
        }
    }

    const indicador = { estado, texto: textoIndicador(estado, Boolean(info), requiereToque) };

    if (!info) {
        return (
            <Portada
                irALogin={irALogin}
                indicador={indicador}
                falla={falla}
                requiereToque={requiereToque}
                alTocar={activarConToque}
                alInterrumpir={interrumpir}
            />
        );
    }

    return (
        <VistaResidente info={info} indicador={indicador} falla={falla} irALogin={irALogin} alInterrumpir={interrumpir} />
    );
}

function VistaResidente({ info, indicador, falla, irALogin, alInterrumpir }) {
    const { residente, proxima_medicacion: proximaMedicacion, estado: estadoSalud } = info;

    return (
        <main onClick={alInterrumpir} className="flex min-h-dvh flex-col bg-fondo px-4 py-[clamp(0.5rem,calc(var(--e)*2.5vh),2.5rem)] [--e:0.8] max-sm:[@media(max-height:700px)]:[--e:0.65] sm:px-6 sm:[--e:1] lg:px-10 lg:[--e:1.2] bajo:[--e:0.9]">
            <div className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-[clamp(0.4rem,calc(var(--e)*2.2vh),2rem)]">
                <header className="flex animate-suave items-center justify-between gap-4">
                    <Logo irALogin={irALogin} className="w-[clamp(4.5rem,calc(var(--e)*13vh),11rem)] shrink-0" />
                    <p className="text-right text-[clamp(0.85rem,calc(var(--e)*2vh),1.5rem)] text-contenedor/70">
                        {fechaDeHoy()}
                    </p>
                </header>

                <div className="animate-aparecer text-center">
                    <p className="text-[clamp(1rem,calc(var(--e)*2.6vh),2rem)] text-contenedor">{saludoSegunHora()}</p>
                    <h1 className="break-words font-titulo text-[clamp(1.6rem,min(9vw,calc(var(--e)*6.5vh)),5rem)] font-bold leading-tight text-contenedor">
                        {residente.nombre}
                    </h1>
                </div>

                <div className="@container">
                    <div className="grid gap-[clamp(0.4rem,calc(var(--e)*2vh),2rem)] @2xl:grid-cols-2 @5xl:grid-cols-3 bajo:grid-cols-3">
                        <Tarjeta titulo="Próxima medicación" icono="reloj" retraso={150}>
                            {proximaMedicacion && proximaMedicacion.proxima_toma ? (
                                <>
                                    {(() => {
                                        const { hora, dia, atrasada } = describirToma(proximaMedicacion.proxima_toma);
                                        return (
                                            <>
                                                {(atrasada || dia) && (
                                                    <p className="mb-1 text-[clamp(0.95rem,min(6cqw,calc(var(--e)*2.4vh)),1.6rem)] font-semibold first-letter:uppercase">
                                                        {atrasada ? "Estaba programada" : dia}
                                                        {atrasada && dia ? ` · ${dia}` : ""}
                                                    </p>
                                                )}
                                                <p className="font-titulo text-[clamp(1.75rem,min(18cqw,calc(var(--e)*6.5vh)),5rem)] font-bold leading-none">
                                                    {hora}
                                                </p>
                                                {atrasada && (
                                                    <p className="mt-1 text-[clamp(0.95rem,min(6cqw,calc(var(--e)*2.4vh)),1.6rem)] font-semibold">
                                                        Avísale a tu enfermero
                                                    </p>
                                                )}
                                            </>
                                        );
                                    })()}
                                    <p className="mt-[clamp(0.25rem,calc(var(--e)*1.2vh),1rem)] break-words text-[clamp(1rem,min(7cqw,calc(var(--e)*2.8vh)),2rem)]">
                                        {proximaMedicacion.medicamento}
                                        <span className="text-fondo/70"> · {proximaMedicacion.dosis}</span>
                                    </p>
                                </>
                            ) : (
                                <p className="text-[clamp(1.15rem,min(8cqw,calc(var(--e)*3.4vh)),2rem)] leading-snug">
                                    No hay una próxima toma registrada.
                                </p>
                            )}
                        </Tarjeta>

                        <Tarjeta titulo="¿Cómo estuviste hoy?" icono="corazon" retraso={300}>
                            <p
                                key={estadoSalud}
                                className="animate-suave font-titulo text-[clamp(1.25rem,min(11cqw,calc(var(--e)*4.2vh)),3.25rem)] font-bold leading-tight text-balance"
                            >
                                {MENSAJES_ESTADO[estadoSalud] ?? MENSAJES_ESTADO.sin_datos}
                            </p>
                        </Tarjeta>

                        <Tarjeta
                            titulo="Sobre ti"
                            icono="persona"
                            retraso={450}
                            className="@2xl:col-span-2 @5xl:col-span-1 bajo:col-span-1"
                        >
                            <div className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-[clamp(1rem,6cqw,2.5rem)]">
                                <Dato etiqueta="Edad">
                                    {residente.fecha_nacimiento ? `${calcularEdad(residente.fecha_nacimiento)} años` : "—"}
                                </Dato>
                                <Dato etiqueta="Te gusta">{residente.gustos || "—"}</Dato>
                            </div>
                        </Tarjeta>
                    </div>
                </div>

                {/* Luna: centrada en el espacio que queda debajo de los datos */}
                <div style={{ animationDelay: "500ms" }} className="flex flex-1 animate-aparecer items-center justify-center">
                    <IndicadorLuna
                        {...indicador}
                        nota={indicador.estado === "hablando" ? NOTA_INTERRUMPIR : "Para terminar, di «Oye, Luna, adiós»"}
                    />
                </div>

                <AvisoFalla falla={falla} />
            </div>
        </main>
    );
}

export default InicioResidente;
