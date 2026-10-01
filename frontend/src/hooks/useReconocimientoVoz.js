import { useEffect, useRef, useState } from "react";

const Reconocimiento = window.SpeechRecognition || window.webkitSpeechRecognition;

const ERRORES = {
    "not-allowed": "Necesito permiso para usar el micrófono. Pide ayuda a tu enfermero.",
    "service-not-allowed": "Necesito permiso para usar el micrófono. Pide ayuda a tu enfermero.",
    "audio-capture": "No encuentro el micrófono. Pide ayuda a tu enfermero.",
    network: "No hay conexión a internet para escucharte.",
};

// Escucha una sola frase. escuchar() devuelve lo que se dijo,
// "" si no se escuchó nada, o null si se canceló con detener().
export function useReconocimientoVoz() {
    const [escuchando, setEscuchando] = useState(false);
    const reconocimientoRef = useRef(null);

    useEffect(() => () => reconocimientoRef.current?.abort(), []);

    function escuchar() {
        return new Promise((resolve, reject) => {
            if (!Reconocimiento) {
                reject(new Error("Este navegador no puede escuchar. Usa Chrome o Edge."));
                return;
            }

            const reconocimiento = new Reconocimiento();
            reconocimiento.lang = "es-MX";
            reconocimiento.continuous = false;
            reconocimiento.interimResults = false;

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
                // "no-speech" se resuelve como texto vacio en onend
            };

            reconocimiento.onend = () => {
                reconocimientoRef.current = null;
                setEscuchando(false);
                resolve(cancelado ? null : texto);
            };

            reconocimientoRef.current = reconocimiento;
            setEscuchando(true);
            reconocimiento.start();
        });
    }

    function detener() {
        reconocimientoRef.current?.abort();
    }

    return { escuchando, escuchar, detener };
}
