import { useState } from "react";
import { auth } from "../firebase/config";
import {
    Aviso, AreaTexto, Boton, Campo, Confirmacion, DatoResumen, Formulario, Pagina, Rejilla, Selector, Tarjeta,
} from "../components/ui";
import { API } from "../config";
import { deshacerRegistro } from "../servicios/registros";

const VACIO = {
    frecuencia_cardiaca: "",
    frecuencia_respiratoria: "",
    tension_arterial: "",
    saturacion_oxigeno: "",
    glucosa: "",
    temperatura: "",
    comentarios: "",
    turno: "",
};

// los mismos rangos normales que usa el backend para el estado del dia (services/estado_dia.py)
const RANGOS_NORMALES = {
    frecuencia_cardiaca: [60, 100],
    frecuencia_respiratoria: [12, 24],
    saturacion_oxigeno: [94, 100],
    glucosa: [70, 140],
    temperatura: [35.5, 37.7],
};

function fueraDeRango(campo, valor) {
    const rango = RANGOS_NORMALES[campo];
    const numero = parseFloat(valor);
    if (!rango || Number.isNaN(numero)) return null;
    return numero < rango[0] || numero > rango[1] ? `Fuera del rango normal (${rango[0]}–${rango[1]})` : null;
}

function tensionFueraDeRango(valor) {
    const [sistolica, diastolica] = valor.split("/").map((parte) => parseFloat(parte));
    if (Number.isNaN(sistolica) || Number.isNaN(diastolica)) return null;
    const normal = sistolica >= 90 && sistolica <= 139 && diastolica >= 60 && diastolica <= 89;
    return normal ? null : "Fuera del rango normal (90–139 / 60–89)";
}

function DatosSalud({ residenteId, regresar }) {
    const [datos, setDatos] = useState(VACIO);
    const [aviso, setAviso] = useState(null);
    const [datosConfirmar, setDatosConfirmar] = useState(false);
    const [guardando, setGuardando] = useState(false);

    function cambiar(campo) {
        return (e) => setDatos((anteriores) => ({ ...anteriores, [campo]: e.target.value }));
    }

    async function registrarDatosSalud() {
        setAviso(null);
        setGuardando(true);

        try {
            const usuario = auth.currentUser;

            if (!usuario) {
                setAviso({ tipo: "error", texto: "No hay una sesión iniciada." });
                return;
            }

            const token = await usuario.getIdToken();

            const respuesta = await fetch(
                `${API}/residentes/${residenteId}/salud`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },
                    body: JSON.stringify(datos)
                }
            );

            const resultado = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    resultado.detail || "Error al registrar los datos de salud."
                );
            }

            const guardados = datos;
            setDatos(VACIO);
            setAviso({
                tipo: "exito",
                texto: "Datos de salud registrados correctamente.",
                accion: { texto: "Deshacer", alPulsar: () => deshacer(resultado.salud_id, guardados) },
            });

        } catch (error) {
            console.error(error);
            setAviso({ tipo: "error", texto: error.message });
        } finally {
            setGuardando(false);
            setDatosConfirmar(false);
        }
    }

    async function deshacer(saludId, guardados) {
        try {
            await deshacerRegistro(residenteId, "salud", saludId);
            // los datos regresan al formulario para corregirlos
            setDatos(guardados);
            setAviso({ tipo: "info", texto: "Se deshizo el registro. Corrige los datos y vuelve a guardarlos." });
        } catch (error) {
            setAviso({ tipo: "error", texto: error.message });
        }
    }

    return (
        <Pagina
            titulo="❤️ Datos de salud"
            ancho="max-w-3xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario
                    onSubmit={(e) => {
                        e.preventDefault();
                        setAviso(null);
                        setDatosConfirmar(true);
                    }}
                >
                    <Rejilla>
                        <Campo
                            etiqueta="Frecuencia cardiaca (lpm)"
                            type="number"
                            inputMode="numeric"
                            min="20"
                            max="250"
                            placeholder="Ej. 72"
                            value={datos.frecuencia_cardiaca}
                            onChange={cambiar("frecuencia_cardiaca")}
                            required
                        />

                        <Campo
                            etiqueta="Frecuencia respiratoria (rpm)"
                            type="number"
                            inputMode="numeric"
                            min="4"
                            max="60"
                            placeholder="Ej. 16"
                            value={datos.frecuencia_respiratoria}
                            onChange={cambiar("frecuencia_respiratoria")}
                            required
                        />

                        <Campo
                            etiqueta="Tensión arterial (mmHg)"
                            type="text"
                            inputMode="numeric"
                            pattern="\d{2,3}\s*/\s*\d{2,3}"
                            title="Escribe la tensión como sistólica/diastólica, por ejemplo 120/80"
                            placeholder="Ej. 120/80"
                            value={datos.tension_arterial}
                            onChange={cambiar("tension_arterial")}
                            required
                        />

                        <Campo
                            etiqueta="Saturación de oxígeno (%)"
                            type="number"
                            inputMode="numeric"
                            min="50"
                            max="100"
                            placeholder="Ej. 96"
                            value={datos.saturacion_oxigeno}
                            onChange={cambiar("saturacion_oxigeno")}
                            required
                        />

                        <Campo
                            etiqueta="Glucosa (mg/dL)"
                            type="number"
                            inputMode="numeric"
                            min="20"
                            max="600"
                            placeholder="Ej. 100"
                            value={datos.glucosa}
                            onChange={cambiar("glucosa")}
                            required
                        />

                        <Campo
                            etiqueta="Temperatura (°C)"
                            type="number"
                            inputMode="decimal"
                            min="30"
                            max="45"
                            step="0.1"
                            placeholder="Ej. 36.5"
                            value={datos.temperatura}
                            onChange={cambiar("temperatura")}
                            required
                        />
                    </Rejilla>

                    <AreaTexto
                        etiqueta="Comentarios"
                        rows="3"
                        placeholder="Comentarios"
                        value={datos.comentarios}
                        onChange={cambiar("comentarios")}
                    />

                    <Selector
                        etiqueta="Turno"
                        value={datos.turno}
                        onChange={cambiar("turno")}
                        required
                    >
                        <option value="">Selecciona el turno</option>
                        <option value="Matutino">Matutino</option>
                        <option value="Vespertino">Vespertino</option>
                        <option value="Nocturno">Nocturno</option>
                    </Selector>

                    <Aviso {...aviso} />

                    <Boton type="submit">
                        Revisar datos de salud
                    </Boton>
                </Formulario>
            </Tarjeta>

            {datosConfirmar && (
                <Confirmacion
                    titulo="Confirmar datos de salud"
                    pregunta="¿Confirmas que estos datos son correctos?"
                    guardando={guardando}
                    alCancelar={() => setDatosConfirmar(false)}
                    alConfirmar={registrarDatosSalud}
                >
                    <DatoResumen etiqueta="Frecuencia cardiaca" valor={`${datos.frecuencia_cardiaca} lpm`}
                        alerta={fueraDeRango("frecuencia_cardiaca", datos.frecuencia_cardiaca)} />
                    <DatoResumen etiqueta="Frecuencia respiratoria" valor={`${datos.frecuencia_respiratoria} rpm`}
                        alerta={fueraDeRango("frecuencia_respiratoria", datos.frecuencia_respiratoria)} />
                    <DatoResumen etiqueta="Tensión arterial" valor={datos.tension_arterial}
                        alerta={tensionFueraDeRango(datos.tension_arterial)} />
                    <DatoResumen etiqueta="Saturación de oxígeno" valor={`${datos.saturacion_oxigeno} %`}
                        alerta={fueraDeRango("saturacion_oxigeno", datos.saturacion_oxigeno)} />
                    <DatoResumen etiqueta="Glucosa" valor={`${datos.glucosa} mg/dL`}
                        alerta={fueraDeRango("glucosa", datos.glucosa)} />
                    <DatoResumen etiqueta="Temperatura" valor={`${datos.temperatura} °C`}
                        alerta={fueraDeRango("temperatura", datos.temperatura)} />
                    <DatoResumen etiqueta="Turno" valor={datos.turno} />
                    <DatoResumen etiqueta="Comentarios" valor={datos.comentarios.trim() || "Sin comentarios"} ancho />
                </Confirmacion>
            )}
        </Pagina>
    );
}

export default DatosSalud;
