import { Boton, Icono, Pagina, Tarjeta } from "../components/ui";
import ReportesPorVoz from "../components/ReportesPorVoz";

function Dueno({cerrarSesion,irARegistroResidente,irAreportes}){
    return(
        <Pagina
            titulo="🏠 Panel administrativo"
            subtitulo="Administra la información de la casa."
            ancho="max-w-3xl"
            accion={{ texto: "Cerrar sesión", icono: "salir", alPulsar: cerrarSesion }}
        >
            <Tarjeta>
                <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
                    <div className="flex items-center gap-5">
                        <Icono nombre="persona" className="h-10 w-10 shrink-0 text-fondo/70" />
                        <div>
                            <h2 className="font-titulo text-2xl font-bold">👵 Residentes</h2>
                            <p className="mt-1 text-lg text-fondo/70">
                                Da de alta a un nuevo residente con su familiar, médico y medicamentos.
                            </p>
                        </div>
                    </div>

                    <Boton onClick={irARegistroResidente} className="shrink-0">
                        <Icono nombre="mas" className="h-5 w-5" />
                        Registrar residente
                    </Boton>
                    <Boton onClick={irAreportes} className="shrink-0">
                        <Icono nombre="documento" className="h-5 w-5" />
                        Reportes
                    </Boton>
                </div>
            </Tarjeta>

            <div className="mt-6">
                <ReportesPorVoz />
            </div>
        </Pagina>
    );
}

export default Dueno
