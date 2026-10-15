import { useState } from "react";
import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Confirmacion, DatoResumen, Formulario, Pagina, Rejilla, Tarjeta } from "../components/ui";
import { API } from "../config";
import { deshacerRegistro } from "../servicios/registros";

const VACIO = {
    desayuno: "",
    colacion1: "",
    comida: "",
    colacion2: "",
    cena: "",
    ingreso_liquido_turno: "",
    ingreso_ensure_turno: "",
};

function Comidas({ residenteId, regresar }) {
    const [datos, setDatos] = useState(VACIO);
    const [comidasConfirmar, setComidasConfirmar] = useState(false);
    const [aviso, setAviso] = useState(null);
    const [guardando, setGuardando] = useState(false);

    function cambiar(campo) {
        return (e) => setDatos((anteriores) => ({ ...anteriores, [campo]: e.target.value }));
    }

    async function registrarComidas() {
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
                `${API}/residentes/${residenteId}/comidas`,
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
                throw new Error(resultado.detail || "Error al registrar los datos de comida."
                );
            }

            const guardados = datos;
            setDatos(VACIO);
            setAviso({
                tipo: "exito",
                texto: "Datos de comida registrados correctamente.",
                accion: { texto: "Deshacer", alPulsar: () => deshacer(resultado.comida_id, guardados) },
            });

        } catch (error) {
            console.error(error);
            setAviso({ tipo: "error", texto: error.message });
        } finally {
            setGuardando(false);
            setComidasConfirmar(false);
        }
    }

    async function deshacer(comidaId, guardados) {
        try {
            await deshacerRegistro(residenteId, "comidas", comidaId);
            setDatos(guardados);
            setAviso({ tipo: "info", texto: "Se deshizo el registro. Corrige los datos y vuelve a guardarlos." });
        } catch (error) {
            setAviso({ tipo: "error", texto: error.message });
        }
    }

    return (
        <Pagina
            titulo="🍽️ Registro de comidas"
            ancho="max-w-3xl"
            accion={{ texto: "Regresar", alPulsar: regresar }}
        >
            <Tarjeta>
                <Formulario
                    onSubmit={(e) => {
                        e.preventDefault();
                        setAviso(null);
                        setComidasConfirmar(true);
                    }}
                >
                    <Rejilla>
                        <Campo etiqueta="Desayuno" type="text" placeholder="Describe el desayuno" value={datos.desayuno}
                            onChange={cambiar("desayuno")} required
                        />

                        <Campo etiqueta="Colación 1" type="text" placeholder="Describe la colación" value={datos.colacion1}
                            onChange={cambiar("colacion1")} required
                        />

                        <Campo etiqueta="Comida" type="text" placeholder="Describe la comida" value={datos.comida}
                            onChange={cambiar("comida")} required
                        />

                        <Campo etiqueta="Colación 2" type="text" placeholder="Describe la colación" value={datos.colacion2}
                            onChange={cambiar("colacion2")} required
                        />

                        <Campo etiqueta="Cena" type="text" placeholder="Describe la cena" value={datos.cena}
                            onChange={cambiar("cena")} required
                        />
                    </Rejilla>

                    <Rejilla>
                        <Campo etiqueta="Ingreso líquido en el turno" type="text" placeholder="Cantidad de líquidos"
                            value={datos.ingreso_liquido_turno}
                            onChange={cambiar("ingreso_liquido_turno")} required
                        />

                        <Campo etiqueta="Ingreso de Ensure en el turno" type="text" placeholder="Cantidad de Ensure"
                            value={datos.ingreso_ensure_turno}
                            onChange={cambiar("ingreso_ensure_turno")} required
                        />
                    </Rejilla>

                    <Aviso {...aviso} />

                    <Boton type="submit">Revisar comidas</Boton>
                </Formulario>
            </Tarjeta>

            {comidasConfirmar && (
                <Confirmacion
                    titulo="Confirmar comidas"
                    pregunta="¿Confirmas que estos datos de comida son correctos?"
                    guardando={guardando}
                    alCancelar={() => setComidasConfirmar(false)}
                    alConfirmar={registrarComidas}
                >
                    <DatoResumen etiqueta="Desayuno" valor={datos.desayuno} />
                    <DatoResumen etiqueta="Colación 1" valor={datos.colacion1} />
                    <DatoResumen etiqueta="Comida" valor={datos.comida} />
                    <DatoResumen etiqueta="Colación 2" valor={datos.colacion2} />
                    <DatoResumen etiqueta="Cena" valor={datos.cena} />
                    <DatoResumen etiqueta="Ingreso líquido" valor={datos.ingreso_liquido_turno} />
                    <DatoResumen etiqueta="Ingreso de Ensure" valor={datos.ingreso_ensure_turno} ancho />
                </Confirmacion>
            )}
        </Pagina>
    );
}

export default Comidas;
