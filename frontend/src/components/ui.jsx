import { useEffect } from "react";
import logo from "../assets/logo.png";

const ICONOS = {
    luna: <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />,
    reloj: (
        <>
            <circle cx="12" cy="12" r="9" />
            <path d="M12 7v5l3 2" />
        </>
    ),
    corazon: <path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21.2l7.8-7.7 1-1.1a5.5 5.5 0 0 0 0-7.8z" />,
    persona: (
        <>
            <circle cx="12" cy="7" r="4" />
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
        </>
    ),
    mas: <path d="M12 5v14M5 12h14" />,
    flecha: <path d="M19 12H5m6-6-6 6 6 6" />,
    salir: <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4m7 14 5-5-5-5m5 5H9" />,
    documento: (
        <>
            <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" />
            <path d="M14 3v5h5M9 13h6M9 17h6" />
        </>
    ),
    microfono: (
        <>
            <rect x="9" y="2" width="6" height="12" rx="3" />
            <path d="M5 11a7 7 0 0 0 14 0M12 18v3M8.5 21h7" />
        </>
    ),
};

export function Icono({ nombre, className = "h-7 w-7" }) {
    return (
        <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
            className={className}
        >
            {ICONOS[nombre]}
        </svg>
    );
}

const BASE_BOTON =
    "inline-flex touch-manipulation items-center justify-center gap-2 rounded-xl px-6 py-3.5 text-lg font-semibold transition duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98] focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-accion/60 disabled:pointer-events-none disabled:opacity-50";

const VARIANTES_BOTON = {
    primario: "bg-accion text-contenedor hover:brightness-105",
    contorno: "border-2 border-accion text-accion hover:bg-accion hover:text-contenedor",
    fantasma: "border-2 border-contenedor/25 text-contenedor hover:bg-contenedor/5",
};

export function Boton({ variante = "primario", className = "", children, ...props }) {
    return (
        <button
            type="button"
            className={`${BASE_BOTON} ${VARIANTES_BOTON[variante]} ${className}`}
            {...props}
        >
            {children}
        </button>
    );
}

export function Pagina({ titulo, subtitulo, accion, ancho = "max-w-3xl", centrado = false, children }) {
    return (
        <main
            className={`min-h-dvh bg-fondo px-5 py-8 md:px-10 md:py-10 ${centrado ? "flex flex-col justify-center" : ""}`}
        >
            <div className={`mx-auto w-full ${ancho}`}>
                <header className="mb-8 flex animate-suave items-center justify-between gap-4 text-contenedor">
                    <img
                        src={logo}
                        alt="La Casa de las Lunas Lindavista"
                        draggable="false"
                        className="h-12 w-auto select-none md:h-16"
                    />
                    {accion && (
                        <Boton variante="fantasma" className="px-4! py-2.5!" onClick={accion.alPulsar}>
                            <Icono nombre={accion.icono ?? "flecha"} className="h-5 w-5" />
                            {accion.texto}
                        </Boton>
                    )}
                </header>

                <div className="animate-aparecer">
                    {titulo && (
                        <h1 className="font-titulo text-4xl font-bold text-contenedor md:text-5xl">{titulo}</h1>
                    )}
                    {subtitulo && <p className="mt-2 text-lg text-contenedor/70 md:text-xl">{subtitulo}</p>}
                    <div className={titulo ? "mt-8" : ""}>{children}</div>
                </div>
            </div>
        </main>
    );
}

export function Tarjeta({ titulo, icono, retraso = 0, className = "", children }) {
    return (
        <section
            style={retraso ? { animationDelay: `${retraso}ms` } : undefined}
            className={`animate-aparecer rounded-3xl bg-contenedor p-6 text-fondo shadow-xl shadow-contenedor/10 md:p-8 ${className}`}
        >
            {titulo && (
                <h2 className="mb-6 flex items-center gap-3 font-titulo text-2xl font-bold">
                    {icono && <Icono nombre={icono} className="h-6 w-6 text-fondo/70" />}
                    {titulo}
                </h2>
            )}
            {children}
        </section>
    );
}

export function Subtitulo({ children }) {
    return (
        <h3 className="mt-4 border-b border-fondo/15 pb-2 font-titulo text-xl font-bold text-fondo">
            {children}
        </h3>
    );
}

export function Formulario({ className = "", ...props }) {
    return <form className={`flex flex-col gap-5 ${className}`} {...props} />;
}

export function Rejilla({ children, className = "" }) {
    return <div className={`grid gap-5 md:grid-cols-2 ${className}`}>{children}</div>;
}

const ENTRADA =
    "mt-2 block w-full rounded-xl border-2 border-transparent bg-fondo px-4 py-3 text-lg text-contenedor placeholder:text-contenedor/45 transition-colors duration-200 focus:border-accion focus:outline-none";

function Etiqueta({ texto, className, children }) {
    return (
        <label className={`block ${className}`}>
            <span className="text-base font-medium text-fondo/80">{texto}</span>
            {children}
        </label>
    );
}

export function Campo({ etiqueta, className = "", ...props }) {
    return (
        <Etiqueta texto={etiqueta} className={className}>
            <input className={ENTRADA} {...props} />
        </Etiqueta>
    );
}

export function Selector({ etiqueta, className = "", children, ...props }) {
    return (
        <Etiqueta texto={etiqueta} className={className}>
            <select className={ENTRADA} {...props}>
                {children}
            </select>
        </Etiqueta>
    );
}

export function AreaTexto({ etiqueta, className = "", ...props }) {
    return (
        <Etiqueta texto={etiqueta} className={className}>
            <textarea className={`${ENTRADA} resize-y`} {...props} />
        </Etiqueta>
    );
}

// Dato de solo lectura: etiqueta tenue y valor
export function Dato({ etiqueta, children }) {
    return (
        <div>
            <p className="text-base text-fondo/70">{etiqueta}</p>
            <p className="mt-0.5 text-xl font-semibold leading-snug">{children || "—"}</p>
        </div>
    );
}

const ESTILOS_AVISO = {
    info: "bg-fondo/10",
    exito: "bg-emerald-600 text-white",
    error: "bg-red-700 text-white",
};

// mensaje de resultado: verde si salio bien, rojo si fallo; `accion` agrega un boton (p. ej. "Deshacer")
export function Aviso({ tipo = "info", texto, accion, children }) {
    const contenido = texto ?? children;
    if (!contenido) return null;
    return (
        <div
            key={contenido}
            role={tipo === "error" ? "alert" : "status"}
            className={`animate-suave flex flex-wrap items-center justify-between gap-3 rounded-xl px-4 py-3 text-lg ${ESTILOS_AVISO[tipo]}`}
        >
            <p>
                {tipo === "exito" && "✓ "}
                {contenido}
            </p>
            {accion && (
                <button
                    type="button"
                    onClick={accion.alPulsar}
                    disabled={accion.desactivado}
                    className="touch-manipulation rounded-lg border-2 border-current px-4 py-1.5 font-semibold transition hover:bg-white/15 disabled:opacity-50"
                >
                    {accion.texto}
                </button>
            )}
        </div>
    );
}

// ventana para revisar los datos antes de guardarlos; Escape o tocar fuera la cierra
export function Confirmacion({
    titulo,
    descripcion = "Revisa la información antes de guardarla.",
    pregunta,
    guardando = false,
    alCancelar,
    alConfirmar,
    children,
}) {
    useEffect(() => {
        function alTeclear(evento) {
            if (evento.key === "Escape" && !guardando) alCancelar();
        }
        window.addEventListener("keydown", alTeclear);
        return () => window.removeEventListener("keydown", alTeclear);
    }, [guardando, alCancelar]);

    return (
        <div
            onClick={guardando ? undefined : alCancelar}
            className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-contenedor/60 p-4 backdrop-blur-sm"
        >
            <div
                role="dialog"
                aria-modal="true"
                aria-labelledby="titulo-confirmacion"
                onClick={(evento) => evento.stopPropagation()}
                className="animate-suave my-auto w-full max-w-lg rounded-3xl bg-contenedor p-6 text-fondo shadow-2xl md:p-8"
            >
                <h2 id="titulo-confirmacion" className="font-titulo text-2xl font-bold">
                    {titulo}
                </h2>
                {descripcion && <p className="mt-2 text-lg text-fondo/70">{descripcion}</p>}
                {children && <div className="mt-5 grid gap-3 sm:grid-cols-2">{children}</div>}
                {pregunta && <p className="mt-5 text-lg">{pregunta}</p>}

                <div className="mt-6 flex flex-wrap justify-end gap-3">
                    <Boton variante="contorno" onClick={alCancelar} disabled={guardando}>
                        Corregir
                    </Boton>
                    <Boton onClick={alConfirmar} disabled={guardando} autoFocus>
                        {guardando ? "Guardando..." : "Confirmar y guardar"}
                    </Boton>
                </div>
            </div>
        </div>
    );
}

export function DatoResumen({ etiqueta, valor, alerta, ancho = false }) {
    return (
        <div className={`rounded-xl bg-fondo/10 p-3 ${ancho ? "sm:col-span-2" : ""}`}>
            <p className="text-sm text-fondo/70">{etiqueta}</p>
            <p className="mt-1 break-words text-lg font-semibold">{valor || "—"}</p>
            {alerta && <p className="mt-1 text-sm font-semibold text-amber-300">⚠ {alerta}</p>}
        </div>
    );
}

export function Bloque({ children, className = "", retraso = 0 }) {
    return (
        <div
            style={retraso ? { animationDelay: `${retraso}ms` } : undefined}
            className={`animate-aparecer rounded-2xl border border-fondo/15 bg-fondo/5 p-5 ${className}`}
        >
            {children}
        </div>
    );
}
