import { useEffect, useState} from "react";
import Login from "./pages/LoginEnfermero";
import RegistroEnfermero from "./pages/RegistroEnfemeros";
import Principal from "./pages/PanelEnfermeros";
import Dueno from "./pages/Dueno";
import DatosSalud from "./pages/DatosSalud";
import Egresos from "./pages/Egresos";
import Comidas from "./pages/comidas";
import Medicamentos from "./pages/Medicamentos";
import DatosResidente from "./pages/DatosResidente";
import InicioResidente from "./pages/InicioResidente";
import RegistroResidente from "./pages/RegistroResidente";
import Reportes from "./pages/Reportes";

import { signOut } from "firebase/auth";
import { auth } from "./firebase/config";

// paginas que se pueden ver sin iniciar sesion
const PAGINAS_PUBLICAS = new Set(["inicioResidente", "login", "registro"]);

function App(){
  const[pagina,setPagina]=useState("inicioResidente");
  const[residenteSeleccionado,setResidenteSeleccionado]=useState(null);

  // cada cambio de pagina queda en el historial: el boton "Atras" del navegador regresa
  // a la pagina anterior en lugar de salir de la aplicacion
  function navegar(nueva, residente = null){
    setPagina(nueva);
    setResidenteSeleccionado(residente);
    window.history.pushState({ pagina: nueva, residente }, "", `#${nueva}`);
  }

  useEffect(() => {
    window.history.replaceState({ pagina: "inicioResidente", residente: null }, "", window.location.pathname);

    function alRegresar(evento){
      const estado = evento.state ?? { pagina: "inicioResidente", residente: null };
      // tras cerrar sesion, "Atras" no debe volver a mostrar una pagina del personal
      const destino = PAGINAS_PUBLICAS.has(estado.pagina) || auth.currentUser ? estado.pagina : "login";
      setPagina(destino);
      setResidenteSeleccionado(estado.residente ?? null);
    }

    window.addEventListener("popstate", alRegresar);
    return () => window.removeEventListener("popstate", alRegresar);
  }, []);

  async function cerrarSesion(){
    await signOut(auth);
    navegar("inicioResidente");
  }

  if(pagina=="registro"){
    return (
    <RegistroEnfermero
      irALogin={()=>navegar("login")}
    />
    );
  }

  if(pagina==="registroResidente"){
    return(
      <RegistroResidente
        regresar={()=>navegar("dueno")}
      />
    );
  }

  if(pagina==="dueno"){
    return(
      <Dueno
        cerrarSesion={cerrarSesion}
        irARegistroResidente={()=>navegar("registroResidente")}
        irAreportes={() => navegar("reportes")}

      />
    );
  }

if (pagina === "datosResidente") {
    return (
        <DatosResidente
            residenteId={residenteSeleccionado}
            regresar={() => navegar("principal")}
        />
    );
}


  if(pagina=="principal"){
    return(
      <Principal
      cerrarSesion={cerrarSesion}
      irADatosSalud={(id)=>navegar("datosSalud", id)}
      irADatosResidente={(id) => navegar("datosResidente", id)}
      irAEgresos={(id) => navegar("egresos", id)}
      irAComidas={(id) => navegar("comidas", id)}
      irAMedicamentos={(id) => navegar("medicamentos", id)}
      />
    );
  }

  if(pagina==="datosSalud"){
    return(
      <DatosSalud
         residenteId={residenteSeleccionado}
         regresar={() => navegar("principal")}
      />
    )
  }

  if (pagina === "egresos") {
    return (
        <Egresos
            residenteId={residenteSeleccionado}
            regresar={() => navegar("principal")}
        />
    );
}

if (pagina === "comidas") {
    return (
        <Comidas
            residenteId={residenteSeleccionado}
            regresar={() => navegar("principal")}
        />
    );
}

if (pagina === "medicamentos") {
    return (
        <Medicamentos
            residenteId={residenteSeleccionado}
            regresar={() => navegar("principal")}
        />
    );
}

if (pagina === "inicioResidente") {
    return (
        <InicioResidente
            irALogin={() => navegar("login")}
        />
    );
}
if (pagina === "reportes") {
    return (
        <Reportes
            regresar={() => navegar("dueno")}
        />
    );
}


  return(
    <Login
    irARegistro={()=>navegar("registro")}
    irAPrincipal={()=>navegar("principal")}
    irDueno={()=>navegar("dueno")}
    irAInicio={()=>navegar("inicioResidente")}
    />
  );
}

export default App;
