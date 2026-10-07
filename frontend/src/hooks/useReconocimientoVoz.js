import { useEffect, useRef, useState } from "react";

const Reconocimiento = window.SpeechRecognition || window.webkitSpeechRecognition;

const ERRORES = {
    "not-allowed": "Necesito permiso para usar el micrófono. Pide ayuda a tu enfermero.",
    "service-not-allowed": "Necesito permiso para usar el micrófono. Pide ayuda a tu enfermero.",
    "audio-capture": "No encuentro el micrófono. Pide ayuda a tu enfermero.",
    network: "No hay conexión a internet para escucharte.",
};
const SIN_SOPORTE = "Este navegador no puede escuchar. Usa Chrome o Edge.";

const ERRORES_FATALES = ["not-allowed", "service-not-allowed", "audio-capture"];
const ESPERA_REINTENTO_MS = 1000;
const ESPERA_MAXIMA_MS = 5000;

const PREFIJOS = "oye|oiga|oi|oie|olle|hoy|hey|ey|hola|ok|okey";
const CON_PREFIJO = new RegExp(`\\b(?:${PREFIJOS})[\\s,.!¡]+luna\\b[\\s,.!¡?¿]*`, "i");
const AL_INICIO = /^[\s¡¿]*luna\b[\s,.!¡?¿]*/i;

export function separarPalabraClave(texto) {
    const encontrada = texto.match(CON_PREFIJO) || texto.match(AL_INICIO);
    if (!encontrada) return null;
    return { comando: texto.slice(encontrada.index + encontrada[0].length).trim() };
}

export function quitarPalabraClave(texto) {
    return separarPalabraClave(texto)?.comando ?? texto.trim();
}

const nuevoReconocimiento = (continuo) => {
    const reconocimiento = new Reconocimiento();
    reconocimiento.lang = "es-MX";
    reconocimiento.continuous = continuo;
    reconocimiento.interimResults = false;
    return reconocimiento;
};

export function useReconocimientoVoz() {
    const [modo, setModo] = useState(null);
    const cancelarRef = useRef(null);

    useEffect(() => () => cancelarRef.current?.(), []);

    // el microfono es uno solo: una escucha nueva cancela la anterior
    function tomarMicrofono(cancelar, nuevoModo) {
        cancelarRef.current?.();
        cancelarRef.current = cancelar;
        setModo(nuevoModo);
    }

    // cada escucha solo limpia lo suyo: una que termina tarde (p. ej. por el doble montaje
    // de React en desarrollo) no debe borrar la cancelacion de la escucha que ya empezo
    function soltarMicrofono(cancelar) {
        if (cancelarRef.current !== cancelar) return;
        cancelarRef.current = null;
        setModo(null);
    }

    function escuchar() {
        return new Promise((resolve, reject) => {
            if (!Reconocimiento) {
                reject(new Error(SIN_SOPORTE));
                return;
            }

            const reconocimiento = nuevoReconocimiento(false);
            let texto = "";
            let cancelado = false;
            let terminado = false;

            const cancelar = () => reconocimiento.abort();
            const terminar = (valor) => {
                if (terminado) return;
                terminado = true;
                soltarMicrofono(cancelar);
                resolve(valor);
            };

            reconocimiento.onresult = (evento) => {
                const resultado = evento.results[0];
                texto = resultado[0].transcript;
                if (resultado.isFinal) {
                    // se entrega en cuanto llega: el navegador tarda en cerrar el reconocimiento
                    terminar(texto);
                    reconocimiento.abort();
                }
            };

            reconocimiento.onerror = (evento) => {
                if (terminado) return;
                if (evento.error === "aborted") {
                    cancelado = true;
                } else if (ERRORES[evento.error]) {
                    terminado = true;
                    soltarMicrofono(cancelar);
                    reject(new Error(ERRORES[evento.error]));
                }
            };

            reconocimiento.onend = () => terminar(cancelado ? null : texto);

            tomarMicrofono(cancelar, "frase");
            reconocimiento.start();
        });
    }

    function esperarPalabraClave() {
        return new Promise((resolve, reject) => {
            if (!Reconocimiento) {
                reject(new Error(SIN_SOPORTE));
                return;
            }

            let cancelado = false;
            let resultado = null;
            let fallo = null;
            let espera = 0;
            let temporizador = null;
            let actual = null;

            let cancelar = null;
            const terminar = (valor) => {
                soltarMicrofono(cancelar);
                resolve(valor);
            };

            const iniciar = () => {
                temporizador = null;
                if (cancelado) return terminar(null);

                actual = nuevoReconocimiento(true);
                let errorDeRed = false;

                actual.onresult = (evento) => {
                    for (let i = evento.resultIndex; i < evento.results.length; i++) {
                        if (!evento.results[i].isFinal) continue;
                        const separado = separarPalabraClave(evento.results[i][0].transcript);
                        if (separado) {
                            resultado = separado;
                            actual.abort();
                            return;
                        }
                    }
                    espera = 0;
                };

                actual.onerror = (evento) => {
                    if (ERRORES_FATALES.includes(evento.error)) {
                        fallo = new Error(ERRORES[evento.error]);
                    } else if (evento.error === "network") {
                        errorDeRed = true;
                        espera = Math.min(Math.max(espera * 2, ESPERA_REINTENTO_MS), ESPERA_MAXIMA_MS);
                    }
                };

                actual.onend = () => {
                    actual = null;
                    if (resultado) return terminar(resultado);
                    if (cancelado) return terminar(null);
                    if (fallo) {
                        soltarMicrofono(cancelar);
                        return reject(fallo);
                    }
                    // una sesion sin error de red no debe heredar la espera de fallas anteriores
                    if (!errorDeRed) espera = 0;
                    temporizador = setTimeout(iniciar, espera);
                };

                try {
                    actual.start();
                } catch {
                    actual = null;
                    temporizador = setTimeout(iniciar, ESPERA_REINTENTO_MS);
                }
            };

            cancelar = () => {
                cancelado = true;
                if (actual) {
                    actual.abort();
                } else {
                    clearTimeout(temporizador);
                    terminar(null);
                }
            };
            tomarMicrofono(cancelar, "palabra_clave");
            iniciar();
        });
    }

    function detener() {
        cancelarRef.current?.();
    }

    return { modo, escuchando: modo === "frase", escuchar, esperarPalabraClave, detener };
}
