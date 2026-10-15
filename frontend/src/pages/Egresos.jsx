import { useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Confirmacion, DatoResumen, Formulario, Pagina, Selector, Tarjeta } from "../components/ui";
import { API } from "../config";
import { deshacerRegistro } from "../servicios/registros";

const VACIO = { orina: "", heces: "", vomito: "", turno: "" };

function Egresos({ residenteId, regresar }) {
    const [datos, setDatos] = useState(VACIO);
    const [egresosConfirmar, setEgresosConfirmar] = useState(false);
    const [aviso, setAviso] = useState(null);
    const [guardando, setGuardando] = useState(false);

    function cambiar(campo) {
        return (e) => setDatos((anteriores) => ({ ...anteriores, [campo]: e.target.value }));
    }

    async function registrarEgresos() {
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
                `${API}/residentes/${residenteId}/egresos`,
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
                    resultado.detail || "Error al registrar los egresos."
                );
            }

            const guardados = datos;
            setDatos(VACIO);
            setAviso({
                tipo: "exito",
                texto: "Datos de egresos registrados correctamente.",
                accion: { texto: "Deshacer", alPulsar: () => deshacer(resultado.egresos_id, guardados) },
            });

        } catch (error) {
            console.error(error);
            setAviso({ tipo: "error", texto: error.message });
        } finally {
            setGuardando(false);
            setEgresosConfirmar(false);
        }
    }

    async function deshacer(egresosId, guardados) {
        try {
            await deshacerRegistro(residenteId, "egresos", egresosId);
            setDatos(guardados);
            setAviso({ tipo: "info", texto: "Se deshizo el registro. Corrige los datos y vuelve a guardarlos." });
        } catch (error) {
            setAviso({ tipo: "error", texto: error.message });
        }
    }

    return (
        <Pagina
            titulo="🚽 Registro de egresos"
            ancho="max-w-2xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario
                    onSubmit={(e) => {
                        e.preventDefault();
                        setAviso(null);
                        setEgresosConfirmar(true);
                    }}
                >
                    <Campo
                        etiqueta="Orina"
                        type="text"
                        placeholder="Cantidad o descripción"
                        value={datos.orina}
                        onChange={cambiar("orina")}
                        required
                    />

                    <Campo
                        etiqueta="Heces"
                        type="text"
                        placeholder="Cantidad o descripción"
                        value={datos.heces}
                        onChange={cambiar("heces")}
                        required
                    />

                    <Campo
                        etiqueta="Vómito"
                        type="text"
                        placeholder="Cantidad o descripción"
                        value={datos.vomito}
                        onChange={cambiar("vomito")}
                        required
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
                        Revisar egresos
                    </Boton>
                </Formulario>
            </Tarjeta>

            {egresosConfirmar && (
                <Confirmacion
                    titulo="Confirmar egresos"
                    pregunta="¿Confirmas que estos datos de egresos son correctos?"
                    guardando={guardando}
                    alCancelar={() => setEgresosConfirmar(false)}
                    alConfirmar={registrarEgresos}
                >
                    <DatoResumen etiqueta="Orina" valor={datos.orina} />
                    <DatoResumen etiqueta="Heces" valor={datos.heces} />
                    <DatoResumen etiqueta="Vómito" valor={datos.vomito} />
                    <DatoResumen etiqueta="Turno" valor={datos.turno} />
                </Confirmacion>
            )}
        </Pagina>
    );
}

export default Egresos;
