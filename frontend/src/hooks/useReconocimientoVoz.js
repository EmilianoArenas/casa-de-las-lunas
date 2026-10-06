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
const ESPERA_MAXIMA_MS = 15000;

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

    function escuchar() {
        return new Promise((resolve, reject) => {
            if (!Reconocimiento) {
                reject(new Error(SIN_SOPORTE));
                return;
            }

            const reconocimiento = nuevoReconocimiento(false);
            let texto = "";
            let cancelado = false;

            reconocimiento.onresult = (evento) => {
                texto = evento.results[0][0].transcript;
            };

            reconocimiento.onerror = (evento) => {
                if (evento.error === "aborted") {
                    cancelado = true;
                } else if (ERRORES[evento.error]) {
                    reject(new Error(ERRORES[evento.error]));
                }
            };

            reconocimiento.onend = () => {
                cancelarRef.current = null;
                setModo(null);
                resolve(cancelado ? null : texto);
            };

            cancelarRef.current = () => reconocimiento.abort();
            setModo("frase");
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

            const terminar = (valor) => {
                cancelarRef.current = null;
                setModo(null);
                resolve(valor);
            };

            const iniciar = () => {
                temporizador = null;
                if (cancelado) return terminar(null);

                actual = nuevoReconocimiento(true);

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
                        espera = Math.min(Math.max(espera * 2, ESPERA_REINTENTO_MS), ESPERA_MAXIMA_MS);
                    }
                };

                actual.onend = () => {
                    actual = null;
                    if (resultado) return terminar(resultado);
                    if (cancelado) return terminar(null);
                    if (fallo) {
                        cancelarRef.current = null;
                        setModo(null);
                        return reject(fallo);
                    }
                    temporizador = setTimeout(iniciar, espera);
                };

                try {
                    actual.start();
                } catch {
                    actual = null;
                    temporizador = setTimeout(iniciar, ESPERA_REINTENTO_MS);
                }
            };

            cancelarRef.current = () => {
                cancelado = true;
                if (actual) {
                    actual.abort();
                } else {
                    clearTimeout(temporizador);
                    terminar(null);
                }
            };
            setModo("palabra_clave");
            iniciar();
        });
    }

    function detener() {
        cancelarRef.current?.();
    }

    return { modo, escuchando: modo === "frase", escuchar, esperarPalabraClave, detener };
}
