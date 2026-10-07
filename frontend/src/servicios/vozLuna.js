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
    for (let i = 0; i < dictado.frases.length; i++) {
        await decirFrase(audio, `${API}/voz/dictado/${dictado.id}/${i}`, dictado.frases[i]);
    }
}
