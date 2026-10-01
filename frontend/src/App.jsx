import { useState} from "react";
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

function App(){
  const[pagina,setPagina]=useState("inicioResidente");
  const[residenteSeleccionado,setResidenteSeleccionado]=useState(null);

  async function cerrarSesion(){
    await signOut(auth);
    setPagina("inicioResidente");
  }

  if(pagina=="registro"){
    return (
    <RegistroEnfermero
      irALogin={()=>setPagina("login")}
    />
    );
  }

  if(pagina==="registroResidente"){
    return(
      <RegistroResidente
        regresar={()=>setPagina("dueno")}
      />
    );
  }

  if(pagina==="dueno"){
    return(
      <Dueno
        cerrarSesion={cerrarSesion}
        irARegistroResidente={()=>setPagina("registroResidente")}
        irAreportes={() => setPagina("reportes")}

      />
    );
  }

if (pagina === "datosResidente") {
    return (
        <DatosResidente
            residenteId={residenteSeleccionado}
            regresar={() => setPagina("principal")}
        />
    );
}


  if(pagina=="principal"){
    return(
      <Principal
      cerrarSesion={cerrarSesion}
      irADatosSalud={(id)=>{
        setResidenteSeleccionado(id);
        setPagina("datosSalud");
      }}

      irADatosResidente={(id) => {
        setResidenteSeleccionado(id);
        setPagina("datosResidente");
    }}

       irAEgresos={(id) => {
        setResidenteSeleccionado(id);
        setPagina("egresos");
      }}

      irAComidas={(id) => {
        setResidenteSeleccionado(id);
        setPagina("comidas");
      }}

      irAMedicamentos={(id) => {
        setResidenteSeleccionado(id);
        setPagina("medicamentos");
      }}

      />
    );
  }

  if(pagina==="datosSalud"){
    return(
      <DatosSalud
         residenteId={residenteSeleccionado}
         regresar={() => setPagina("principal")}
      />
    )
  }

  if (pagina === "egresos") {
    return (
        <Egresos
            residenteId={residenteSeleccionado}
            regresar={() => setPagina("principal")}
        />
    );
}

if (pagina === "comidas") {
    return (
        <Comidas
            residenteId={residenteSeleccionado}
            regresar={() => setPagina("principal")}
        />
    );
}

if (pagina === "medicamentos") {
    return (
        <Medicamentos
            residenteId={residenteSeleccionado}
            regresar={() => setPagina("principal")}
        />
    );
}

if (pagina === "inicioResidente") {
    return (
        <InicioResidente
            irALogin={() => setPagina("login")}
        />
    );
}
if (pagina === "reportes") {
    return (
        <Reportes
            regresar={() => setPagina("dueno")}
        />
    );
}


  return(
    <Login
    irARegistro={()=>setPagina("registro")}
    irAPrincipal={()=>setPagina("principal")}
    irDueno={()=>setPagina("dueno")}
    irAInicio={()=>setPagina("inicioResidente")}
    />
  );
}

export default App;

