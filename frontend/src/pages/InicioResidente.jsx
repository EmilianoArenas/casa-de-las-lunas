import { useEffect, useRef, useState } from "react";
import { Boton, Icono } from "../components/ui";
import { useReconocimientoVoz } from "../hooks/useReconocimientoVoz";
import logo from "../assets/logo.png";
import { API } from "../config";


const MENSAJES_ESTADO = {
    normal: "Hoy estás muy fuerte",
    atencion: "Tu enfermero está pendiente de ti",
    sin_datos: "Todavía no se han revisado tus signos de hoy",
};

const AUDIO_SILENCIO = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";

const TOQUES_ACCESO = 5;
const VENTANA_TOQUES_MS = 3000;

// sin tocar la pantalla este tiempo, se regresa a la portada para el siguiente residente
const REGRESAR_A_PORTADA_MS = 2 * 60 * 1000;
// leer en voz alta la informacion en cuanto se encuentra al residente
const LEER_AL_ENCONTRAR = true;
// el backend guarda los audios de un dictado 5 minutos (DICTADO_VIGENCIA en services/voz.py)
const DICTADO_REUTILIZABLE_MS = 4 * 60 * 1000;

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

// tocar el logo 5 veces seguidas abre el acceso del personal
function Logo({ irALogin, className = "" }) {
    const toques = useRef([]);

    function contarToque() {
        const ahora = Date.now();
        toques.current = [...toques.current, ahora].filter((t) => ahora - t < VENTANA_TOQUES_MS);

        if (toques.current.length >= TOQUES_ACCESO) {
            toques.current = [];
            irALogin();
        }
    }

    return (
        <div onClick={contarToque} className={`touch-manipulation select-none ${className}`}>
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
            className={`animate-aparecer rounded-3xl bg-contenedor p-7 text-fondo shadow-xl shadow-contenedor/10 md:p-9 ${className}`}
        >
            <h2 className="mb-6 flex items-center gap-3 text-xl font-semibold text-fondo/70 md:text-2xl">
                <Icono nombre={icono} />
                {titulo}
            </h2>
            {children}
        </section>
    );
}

function Dato({ etiqueta, children }) {
    return (
        <div>
            <p className="text-xl text-fondo/70">{etiqueta}</p>
            <p className="mt-1 text-3xl font-semibold leading-snug md:text-4xl">{children}</p>
        </div>
    );
}

function IconoMicrofono({ className = "h-16 w-16 md:h-20 md:w-20" }) {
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

function IconoAltavoz() {
    return (
        <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
            className="h-16 w-16 md:h-20 md:w-20"
        >
            <path d="M11 5 6 9H3v6h3l5 4z" fill="currentColor" />
            <path d="M15.5 8.5a5 5 0 0 1 0 7" />
            <path d="M18.5 5.5a9 9 0 0 1 0 13" />
        </svg>
    );
}

function BotonCircular({ icono, activo, cargando, verde, grande, etiqueta, etiquetaActiva, ariaLabel, ariaLabelActivo, deshabilitado, alPulsar }) {
    const colorOnda = activo && verde ? "bg-emerald-400" : "bg-accion";
    const tamano = grande ? "h-44 w-44 md:h-56 md:w-56" : "h-32 w-32 md:h-40 md:w-40";

    let estilo = "animate-respirar bg-accion text-contenedor shadow-accion/30";
    if (cargando) {
        estilo = "bg-contenedor text-accion ring-8 ring-accion shadow-contenedor/40";
    } else if (activo) {
        estilo = verde
            ? "bg-emerald-500 text-white ring-8 ring-emerald-300 shadow-emerald-500/40"
            : "bg-contenedor text-accion ring-8 ring-accion shadow-contenedor/40";
    }

    return (
        <div className="flex flex-col items-center gap-5">
            <div className="relative rounded-full bg-accion/15 p-3 md:p-4">
                {activo && (
                    <>
                        <span className={`absolute inset-0 animate-onda rounded-full ${colorOnda}`} />
                        <span
                            style={{ animationDelay: "1.2s" }}
                            className={`absolute inset-0 animate-onda rounded-full ${colorOnda}`}
                        />
                    </>
                )}
                <button
                    type="button"
                    onClick={alPulsar}
                    disabled={deshabilitado}
                    aria-pressed={activo}
                    aria-label={activo ? ariaLabelActivo : ariaLabel}
                    className={`relative flex ${tamano} touch-manipulation items-center justify-center rounded-full shadow-lg transition-all duration-300 ease-out hover:scale-105 active:scale-95 focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-contenedor ${estilo}`}
                >
                    {icono}
                </button>
            </div>
            <p
                key={activo ? etiquetaActiva : etiqueta}
                className="animate-suave text-center text-2xl font-semibold text-contenedor md:text-3xl"
            >
                {activo ? etiquetaActiva : etiqueta}
            </p>
        </div>
    );
}

function hablarConNavegador(texto, alTerminar) {
    if (!("speechSynthesis" in window)) {
        alTerminar();
        return;
    }

    const voces = window.speechSynthesis.getVoices().filter((v) => v.lang.toLowerCase().startsWith("es"));
    const preferida =
        voces.find((v) => /natural|online|neural/i.test(v.name)) ||
        voces.find((v) => /google/i.test(v.name)) ||
        voces[0];

    const locucion = new SpeechSynthesisUtterance(texto);
    locucion.lang = "es-MX";
    locucion.rate = 0.9;
    if (preferida) locucion.voice = preferida;
    locucion.onend = alTerminar;
    locucion.onerror = alTerminar;

    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(locucion);
}

function calcularEdad(fechaNacimiento) {
    const nacimiento = new Date(fechaNacimiento);
    const hoy = new Date();

    let edad = hoy.getFullYear() - nacimiento.getFullYear();
    const diferenciaMes = hoy.getMonth() - nacimiento.getMonth();

    if (diferenciaMes < 0 || (diferenciaMes === 0 && hoy.getDate() < nacimiento.getDate())) {
        edad--;
    }
    return edad;
}

// el audio se crea al tocar un boton para que el navegador permita reproducirlo despues
function prepararAudio() {
    const audio = new Audio(AUDIO_SILENCIO);
    audio.play().catch(() => {});
    return audio;
}

// la entrada completa solo se ve al abrir la pagina; al volver de los datos de un residente es un fundido rapido
let portadaYaMostrada = false;

function Portada({ irALogin, escuchando, buscando, aviso, alPulsarMicrofono }) {
    const [primeraVez] = useState(() => !portadaYaMostrada);

    useEffect(() => {
        portadaYaMostrada = true;
    }, []);

    // devuelve className y style para un elemento con su animacion de entrada
    function entrada(clases, animacion, retraso = 0) {
        if (!primeraVez) return { className: `${clases} animate-suave` };
        return { className: `${clases} ${animacion}`, style: { animationDelay: `${retraso}ms` } };
    }

    return (
        <main className="relative flex min-h-dvh flex-col items-center justify-center overflow-hidden bg-fondo px-6 py-10">
            {/* resplandor suave detras del contenido */}
            <div
                aria-hidden="true"
                {...entrada(
                    "pointer-events-none absolute left-1/2 top-1/2 h-[34rem] w-[34rem] -translate-x-1/2 -translate-y-1/2 rounded-full bg-accion/35 blur-3xl",
                    "animate-brillo"
                )}
            />

            <div className="relative flex w-full max-w-3xl flex-col items-center gap-6 md:gap-8">
                <div {...entrada("", "animate-revelar")}>
                    <Logo irALogin={irALogin} className="w-56 md:w-72" />
                </div>

                <div className="text-center">
                    <p {...entrada("font-titulo text-4xl font-bold text-contenedor md:text-5xl", "animate-entrada", 600)}>
                        {saludoSegunHora()}
                    </p>
                    <p {...entrada("mt-2 text-xl text-contenedor/70 md:text-2xl", "animate-entrada", 800)}>
                        {fechaDeHoy()}
                    </p>
                </div>

                <div {...entrada("", "animate-emerger", 1100)}>
                    <BotonCircular
                        grande
                        icono={<IconoMicrofono className="h-24 w-24 md:h-28 md:w-28" />}
                        activo={escuchando}
                        cargando={buscando}
                        deshabilitado={buscando}
                        etiqueta={buscando ? "Buscando tu información..." : "Toca el botón y di tu nombre"}
                        etiquetaActiva="Te escucho, di tu nombre"
                        ariaLabel="Decir mi nombre"
                        ariaLabelActivo="Dejar de escuchar"
                        alPulsar={alPulsarMicrofono}
                    />
                </div>

                <div role="status" aria-live="polite" className="min-h-28 text-center">
                    {aviso && (
                        <div key={aviso.texto} className="animate-suave rounded-3xl bg-contenedor px-8 py-5 text-fondo">
                            <p className="text-2xl font-semibold md:text-3xl">{aviso.texto}</p>
                            {aviso.escuchado && (
                                <p className="mt-2 text-xl text-fondo/70">Escuché: “{aviso.escuchado}”</p>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </main>
    );
}

function InicioResidente({ irALogin }) {
    const [info, setInfo] = useState(null); // { residente, proxima_medicacion, estado, dictado }
    const [buscando, setBuscando] = useState(false);
    const [aviso, setAviso] = useState(null); // { texto, escuchado }
    const [dictado, setDictado] = useState("inactivo"); // inactivo | cargando | hablando
    const audioRef = useRef(null);
    const solicitudRef = useRef(0);
    const terminarFraseRef = useRef(null);
    const { escuchando, escuchar, detener } = useReconocimientoVoz();

    useEffect(() => () => {
        audioRef.current?.pause();
        window.speechSynthesis?.cancel();
    }, []);

    useEffect(() => {
        if (!info) return;

        let temporizador;
        const reiniciar = () => {
            clearTimeout(temporizador);
            temporizador = setTimeout(volverAPortada, REGRESAR_A_PORTADA_MS);
        };

        reiniciar();
        window.addEventListener("pointerdown", reiniciar);
        return () => {
            clearTimeout(temporizador);
            window.removeEventListener("pointerdown", reiniciar);
        };
    }, [info]);

    async function alternarMicrofono() {
        if (escuchando) {
            detener();
            return;
        }

        const audio = LEER_AL_ENCONTRAR ? prepararAudio() : null;
        setAviso(null);

        let texto;
        try {
            texto = await escuchar();
        } catch (error) {
            setAviso({ texto: error.message });
            return;
        }

        if (texto === null) return; // se cancelo
        if (!texto.trim()) {
            setAviso({ texto: "No te escuché. Toca el botón e intenta otra vez." });
            return;
        }

        setBuscando(true);
        try {
            const respuesta = await fetch(`${API}/portada/buscar?nombre=${encodeURIComponent(texto)}`);
            const datos = await respuesta.json();
            if (!respuesta.ok) {
                setAviso({ texto: datos.detail || "No pude buscar tu información.", escuchado: texto });
                return;
            }

            setInfo({ ...datos, dictadoPreparadoEn: Date.now() });
            if (audio) reproducirDictado(datos.dictado, audio);
        } catch (error) {
            console.error(error);
            setAviso({ texto: "No hay conexión con el sistema. Avisa a tu enfermero." });
        } finally {
            setBuscando(false);
        }
    }

    function detenerDictado() {
        solicitudRef.current++;
        audioRef.current?.pause();
        audioRef.current = null;
        window.speechSynthesis?.cancel();
        terminarFraseRef.current?.();
        setDictado("inactivo");
    }

    function volverAPortada() {
        detenerDictado();
        detener();
        setInfo(null);
        setAviso(null);
    }

    // reproduce una frase y espera a que termine; si su audio falla, la dice la voz del navegador
    function decirFrase(audio, url, texto, vigente, alEmpezar) {
        return new Promise((resolve) => {
            let respaldo = false;
            terminarFraseRef.current = resolve;

            const usarNavegador = () => {
                if (respaldo || !vigente()) return resolve();
                respaldo = true;
                audio.onended = audio.onerror = null;
                alEmpezar();
                hablarConNavegador(texto, resolve);
            };

            audio.onplaying = alEmpezar;
            audio.onended = resolve;
            audio.onerror = usarNavegador;
            audio.src = url;
            audio.play().catch(usarNavegador);
        });
    }

    // dictado = { id, frases }: el backend ya esta sintetizando las frases en orden
    async function reproducirDictado(dictadoPreparado, audio) {
        const solicitud = ++solicitudRef.current;
        const vigente = () => solicitud === solicitudRef.current;
        const alEmpezar = () => vigente() && setDictado("hablando");

        audioRef.current = audio;
        setDictado("cargando");

        const { id, frases } = dictadoPreparado;
        for (let i = 0; i < frases.length && vigente(); i++) {
            await decirFrase(audio, `${API}/voz/dictado/${id}/${i}`, frases[i], vigente, alEmpezar);
        }

        if (vigente()) detenerDictado();
    }

    async function alternarDictado() {
        if (dictado !== "inactivo") {
            detenerDictado();
            return;
        }

        const audio = prepararAudio();

        // el dictado de la busqueda sigue en el backend: se repite sin volver a consultar nada
        if (Date.now() - info.dictadoPreparadoEn < DICTADO_REUTILIZABLE_MS) {
            reproducirDictado(info.dictado, audio);
            return;
        }

        const solicitud = ++solicitudRef.current;
        setDictado("cargando");

        try {
            const respuesta = await fetch(`${API}/portada/${info.residente.id}/dictado`);
            const datos = await respuesta.json();
            if (!respuesta.ok) {
                throw new Error(datos.detail || "Error al preparar el dictado.");
            }
            if (solicitud !== solicitudRef.current) return; // lo detuvieron mientras cargaba

            setInfo((actual) => ({ ...actual, dictado: datos, dictadoPreparadoEn: Date.now() }));
            reproducirDictado(datos, audio);
        } catch (error) {
            console.error(error);
            if (solicitud === solicitudRef.current) detenerDictado();
        }
    }

    if (!info) {
        return (
            <Portada
                irALogin={irALogin}
                escuchando={escuchando}
                buscando={buscando}
                aviso={aviso}
                alPulsarMicrofono={alternarMicrofono}
            />
        );
    }

    const { residente, proxima_medicacion: proximaMedicacion, estado } = info;

    return (
        <main className="min-h-dvh bg-fondo px-6 py-8 md:px-10 md:py-10">
            <div className="mx-auto flex max-w-5xl flex-col gap-8 md:gap-10">
                <header className="flex animate-suave items-center justify-between gap-4">
                    <Logo irALogin={irALogin} className="w-36 md:w-44" />
                    <Boton variante="fantasma" className="px-6! py-4! text-xl!" onClick={volverAPortada}>
                        <Icono nombre="flecha" className="h-6 w-6" />
                        Volver al inicio
                    </Boton>
                </header>

                <div className="animate-aparecer text-center">
                    <p className="text-xl text-contenedor/70 md:text-2xl">{fechaDeHoy()}</p>
                    <p className="mt-3 text-2xl text-contenedor md:text-3xl">{saludoSegunHora()}</p>
                    <h1 className="mt-1 font-titulo text-5xl font-bold text-contenedor md:text-7xl">
                        {residente.nombre}
                    </h1>
                </div>

                <div className="grid gap-6 md:grid-cols-2 md:gap-8">
                    <Tarjeta titulo="Próxima medicación" icono="reloj" retraso={150}>
                        {proximaMedicacion && proximaMedicacion.proxima_toma ? (
                            <>
                                <p className="font-titulo text-6xl font-bold md:text-7xl">
                                    {new Date(proximaMedicacion.proxima_toma).toLocaleTimeString("es-MX", {
                                        hour: "numeric",
                                        minute: "2-digit",
                                    })}
                                </p>
                                <p className="mt-4 text-2xl md:text-3xl">
                                    {proximaMedicacion.medicamento}
                                    <span className="text-fondo/70"> · {proximaMedicacion.dosis}</span>
                                </p>
                            </>
                        ) : (
                            <p className="text-3xl leading-snug">No hay una próxima toma registrada.</p>
                        )}
                    </Tarjeta>

                    <Tarjeta titulo="¿Cómo estuviste hoy?" icono="corazon" retraso={300}>
                        <p
                            key={estado}
                            className="animate-suave font-titulo text-4xl font-bold leading-snug md:text-5xl"
                        >
                            {MENSAJES_ESTADO[estado] ?? MENSAJES_ESTADO.sin_datos}
                        </p>
                    </Tarjeta>

                    <Tarjeta titulo="Sobre ti" icono="persona" retraso={450} className="md:col-span-2">
                        <div className="grid gap-6 md:grid-cols-2 md:gap-8">
                            <Dato etiqueta="Edad">
                                {residente.fecha_nacimiento ? `${calcularEdad(residente.fecha_nacimiento)} años` : "—"}
                            </Dato>
                            <Dato etiqueta="Te gusta">{residente.gustos || "—"}</Dato>
                        </div>
                    </Tarjeta>
                </div>

                <div
                    style={{ animationDelay: "500ms" }}
                    className="flex animate-aparecer justify-center"
                >
                    <BotonCircular
                        icono={<IconoAltavoz />}
                        activo={dictado === "hablando"}
                        cargando={dictado === "cargando"}
                        verde
                        deshabilitado={dictado === "cargando"}
                        etiqueta={dictado === "cargando" ? "Un momento..." : "Toca para escuchar"}
                        etiquetaActiva="Toca para parar"
                        ariaLabel="Escuchar mi información"
                        ariaLabelActivo="Dejar de escuchar"
                        alPulsar={alternarDictado}
                    />
                </div>
            </div>
        </main>
    );
}

export default InicioResidente;
