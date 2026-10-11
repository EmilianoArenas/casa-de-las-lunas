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

// las personas mayores hacen pausas a media frase: la escucha termina tras una pausa real,
// no en el primer silencio corto (que es lo que hace el modo de una sola frase de Chrome)
const PAUSA_TRAS_FRASE_MS = 1200; // silencio despues de un resultado final
const PAUSA_A_MEDIA_PALABRA_MS = 2000; // silencio despues de un resultado provisional
const ESPERA_SIN_VOZ_MS = 8000;
const DURACION_MAXIMA_MS = 20000;
const ALTERNATIVAS = 3;

const PREFIJOS = "oye|oiga|oi|oie|olle|hoy|hey|ey|hola|ok|okey";
const LUNA = "lun(?:a|ita)s?";
const CON_PREFIJO = new RegExp(`\\b(?:${PREFIJOS})[\\s,.!¡]+${LUNA}\\b[\\s,.!¡?¿]*`, "i");
const AL_INICIO = new RegExp(`^[\\s¡¿]*${LUNA}\\b[\\s,.!¡?¿]*`, "i");

export function separarPalabraClave(texto) {
    const encontrada = texto.match(CON_PREFIJO) || texto.match(AL_INICIO);
    if (!encontrada) return null;
    return { comando: texto.slice(encontrada.index + encontrada[0].length).trim() };
}

export function quitarPalabraClave(texto) {
    return separarPalabraClave(texto)?.comando ?? texto.trim();
}

// el reconocimiento es continuo con resultados provisionales: asi se sabe si la persona
// sigue hablando y la frase no se corta a la mitad
const nuevoReconocimiento = () => {
    const reconocimiento = new Reconocimiento();
    reconocimiento.lang = "es-MX";
    reconocimiento.continuous = true;
    reconocimiento.interimResults = true;
    reconocimiento.maxAlternatives = ALTERNATIVAS;
    return reconocimiento;
};

// texto de los resultados desde `desde`, con la mejor alternativa de cada uno
const textoDesde = (resultados, desde = 0) =>
    Array.from(resultados)
        .slice(desde)
        .map((resultado) => resultado[0].transcript.trim())
        .filter(Boolean)
        .join(" ");

const pausaParaTerminar = (resultados) =>
    resultados[resultados.length - 1]?.isFinal ? PAUSA_TRAS_FRASE_MS : PAUSA_A_MEDIA_PALABRA_MS;

// "Oye, Luna" puede venir en cualquiera de las alternativas ("oye lunas", "hoy luna")
function buscarPalabraClave(resultado) {
    for (const alternativa of resultado) {
        const separado = separarPalabraClave(alternativa.transcript);
        if (separado) return separado;
    }
    return null;
}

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

            const reconocimiento = nuevoReconocimiento();
            let texto = "";
            let cancelado = false;
            let terminado = false;
            let silencio = null;

            // la frase se entrega en cuanto acaba la pausa: el navegador tarda en cerrar el reconocimiento
            const entregar = () => {
                terminar(texto);
                reconocimiento.abort();
            };
            const esperarSilencio = (ms) => {
                clearTimeout(silencio);
                silencio = setTimeout(entregar, ms);
            };
            const limite = setTimeout(entregar, DURACION_MAXIMA_MS);

            const cancelar = () => {
                cancelado = true;
                reconocimiento.abort();
            };
            const terminar = (valor) => {
                if (terminado) return;
                terminado = true;
                clearTimeout(silencio);
                clearTimeout(limite);
                soltarMicrofono(cancelar);
                resolve(valor);
            };

            reconocimiento.onresult = (evento) => {
                texto = textoDesde(evento.results);
                esperarSilencio(pausaParaTerminar(evento.results));
            };

            reconocimiento.onerror = (evento) => {
                if (terminado) return;
                if (evento.error === "aborted") {
                    cancelado = true;
                } else if (ERRORES[evento.error]) {
                    terminado = true;
                    clearTimeout(silencio);
                    clearTimeout(limite);
                    soltarMicrofono(cancelar);
                    reject(new Error(ERRORES[evento.error]));
                }
            };

            reconocimiento.onend = () => terminar(cancelado ? null : texto);

            tomarMicrofono(cancelar, "frase");
            esperarSilencio(ESPERA_SIN_VOZ_MS);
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

                const reconocimiento = nuevoReconocimiento();
                actual = reconocimiento;
                let errorDeRed = false;
                let despierta = null; // { indice, comando } del resultado con "Oye, Luna"
                let silencio = null;

                reconocimiento.onresult = (evento) => {
                    espera = 0;
                    if (!despierta) {
                        // la palabra clave solo se acepta en resultados finales: los provisionales cambian
                        for (let i = evento.resultIndex; i < evento.results.length; i++) {
                            if (!evento.results[i].isFinal) continue;
                            const separado = buscarPalabraClave(evento.results[i]);
                            if (separado) {
                                despierta = { indice: i, comando: separado.comando };
                                break;
                            }
                        }
                        if (!despierta) return;
                    }
                    // despues de "Oye, Luna" se sigue escuchando hasta una pausa:
                    // "Oye, Luna... ¿qué medicina me toca?" llega en varios resultados
                    const resto = textoDesde(evento.results, despierta.indice + 1);
                    resultado = { comando: [despierta.comando, resto].filter(Boolean).join(" ") };
                    clearTimeout(silencio);
                    silencio = setTimeout(() => reconocimiento.abort(), pausaParaTerminar(evento.results));
                };

                reconocimiento.onerror = (evento) => {
                    if (ERRORES_FATALES.includes(evento.error)) {
                        fallo = new Error(ERRORES[evento.error]);
                    } else if (evento.error === "network") {
                        errorDeRed = true;
                        espera = Math.min(Math.max(espera * 2, ESPERA_REINTENTO_MS), ESPERA_MAXIMA_MS);
                    }
                };

                reconocimiento.onend = () => {
                    clearTimeout(silencio);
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
                    reconocimiento.start();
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
