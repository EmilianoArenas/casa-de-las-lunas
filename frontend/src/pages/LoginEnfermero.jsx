import { useState } from "react";
import { signInWithEmailAndPassword } from "firebase/auth";

import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Formulario, Pagina, Tarjeta } from "../components/ui";
import { API } from "../config";


function Login({ irARegistro, irAPrincipal, irDueno, irAInicio }) {

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [mensaje, setMensaje] = useState("");


  async function iniciarSesion(e) {
    e.preventDefault();
    setMensaje("");

    try {
        // inicar sesion en firebase
      const resultado =await signInWithEmailAndPassword(
          auth,
          email,
          password
        );
        //token
      const token=await resultado.user.getIdToken();
      const respuesta = await fetch(
      `${API}/me`,
      {
        method: "GET",
        headers: {
          "Authorization": `Bearer ${token}`
        }
      }
    );

    const datos=await respuesta.json()
    if(!respuesta.ok){
        throw new Error(datos.detail || "usuario no autorizado");
    }
    console.log("Usuario:", datos);
    //mandar al panel
    if(datos.rol==="dueno"){
        irDueno()
    }else if(datos.rol==="enfermero"){
        irAPrincipal();
    }


    } catch (error) {
      console.error(error);
      if (error.code ==="auth/invalid-credential" ||error.code=== "auth/wrong-password" || error.code === "auth/user-not-found") {
        setMensaje("Correo o contraseña incorrectos.");
      } else {
        setMensaje(
          "No se pudo iniciar sesión.");
      }
    }
  }


  return (
    <Pagina
      ancho="max-w-md"
      centrado
      accion={{ texto: "Inicio", alPulsar: irAInicio }}
    >
      <Tarjeta titulo="Iniciar sesión">
        <Formulario onSubmit={iniciarSesion}>
          <Campo
            etiqueta="Correo electrónico"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Ingresa tu correo"
            required
          />

          <Campo
            etiqueta="Contraseña"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Ingresa tu contraseña"
            required
          />

          <Boton type="submit">Iniciar sesión</Boton>
        </Formulario>

        <div className="mt-5 flex flex-col gap-5">
          <Aviso>{mensaje}</Aviso>

          <Boton variante="contorno" onClick={irARegistro}>
            Crear cuenta
          </Boton>
        </div>
      </Tarjeta>
    </Pagina>
  );
}


export default Login;
