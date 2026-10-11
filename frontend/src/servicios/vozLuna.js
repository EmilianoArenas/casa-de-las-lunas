import { API } from "../config";

// voz del navegador: respaldo cuando no llega el audio de Google
export function hablarConNavegador(texto, alTerminar) {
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

// descarga el audio de una frase del dictado mientras suena la anterior, para que no haya
// silencio entre frases. Devuelve una URL local, o null si fallo (se usa la voz del navegador)
export function precargarFrase(dictadoId, indice) {
    return fetch(`${API}/voz/dictado/${dictadoId}/${indice}`)
        .then((respuesta) => (respuesta.ok ? respuesta.blob() : Promise.reject(new Error(`HTTP ${respuesta.status}`))))
        .then((audio) => URL.createObjectURL(audio))
        .catch(() => null);
}

// recorre las frases de un dictado con la siguiente ya descargandose; `decir(url, texto)` la reproduce
export async function recorrerDictado({ id, frases }, decir, sigue = () => true) {
    let siguiente = frases.length ? precargarFrase(id, 0) : null;
    for (let i = 0; i < frases.length; i++) {
        const url = await siguiente;
        siguiente = i + 1 < frases.length ? precargarFrase(id, i + 1) : null;
        try {
            if (sigue()) await decir(url, frases[i]);
        } finally {
            if (url) URL.revokeObjectURL(url);
        }
        if (!sigue()) break;
    }
    // si se interrumpio, la frase que ya se estaba descargando tambien se libera
    siguiente?.then((url) => url && URL.revokeObjectURL(url));
}

function decirFrase(audio, url, texto) {
    return new Promise((resolve) => {
        let terminado = false;
        const fin = () => {
            if (terminado) return;
            terminado = true;
            resolve();
        };
        const usarNavegador = () => {
            if (terminado) return;
            audio.onended = audio.onerror = null;
            hablarConNavegador(texto, fin);
        };
        if (!url) return usarNavegador();
        audio.onended = fin;
        audio.onerror = usarNavegador;
        audio.src = url;
        audio.play().catch(usarNavegador);
    });
}

// reproduce un dictado del backend ({ id, frases }) frase por frase;
// sin dictado, el texto lo dice la voz del navegador
export async function reproducirDictado(dictado, texto) {
    if (!dictado) {
        await new Promise((resolve) => hablarConNavegador(texto, resolve));
        return;
    }
    const audio = new Audio();
    await recorrerDictado(dictado, (url, frase) => decirFrase(audio, url, frase));
}
