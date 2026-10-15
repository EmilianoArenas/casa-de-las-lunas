import { useState } from "react";
import { sendPasswordResetEmail, signInWithEmailAndPassword } from "firebase/auth";

import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Formulario, Pagina, Tarjeta } from "../components/ui";
import { API } from "../config";


function Login({ irARegistro, irAPrincipal, irDueno, irAInicio }) {

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [aviso, setAviso] = useState(null);
  const [cargando, setCargando] = useState(false);


  async function iniciarSesion(e) {
    e.preventDefault();
    setAviso(null);
    setCargando(true);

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
    //mandar al panel
    if(datos.rol==="dueno"){
        irDueno()
    }else if(datos.rol==="enfermero"){
        irAPrincipal();
    }


    } catch (error) {
      console.error(error);
      if (error.code ==="auth/invalid-credential" ||error.code=== "auth/wrong-password" || error.code === "auth/user-not-found") {
        setAviso({ tipo: "error", texto: "Correo o contraseña incorrectos." });
      } else if (error.code === "auth/too-many-requests") {
        setAviso({ tipo: "error", texto: "Demasiados intentos. Espera unos minutos o restablece tu contraseña." });
      } else if (error.code === "auth/network-request-failed") {
        setAviso({ tipo: "error", texto: "No hay conexión a internet. Revisa la red e inténtalo de nuevo." });
      } else {
        // sin codigo de Firebase es el mensaje del backend (p. ej. una cuenta sin permiso)
        setAviso({ tipo: "error", texto: error.code ? "No se pudo iniciar sesión." : error.message });
      }
    } finally {
      setCargando(false);
    }
  }

  async function restablecerContrasena() {
    if (!email.trim()) {
      setAviso({ tipo: "error", texto: "Escribe tu correo arriba y vuelve a tocar «¿Olvidaste tu contraseña?»." });
      return;
    }
    setAviso(null);
    try {
      auth.languageCode = "es";
      await sendPasswordResetEmail(auth, email.trim());
      // Firebase no dice si el correo existe: el mensaje no lo da por hecho
      setAviso({ tipo: "exito", texto: "Si el correo está registrado, te llegará un enlace para crear una nueva contraseña." });
    } catch (error) {
      console.error(error);
      setAviso({
        tipo: "error",
        texto: error.code === "auth/invalid-email" ? "El correo no es válido." : "No se pudo enviar el correo. Inténtalo de nuevo.",
      });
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

          <Boton type="submit" disabled={cargando}>
            {cargando ? "Iniciando sesión..." : "Iniciar sesión"}
          </Boton>

          <button
            type="button"
            onClick={restablecerContrasena}
            className="self-center text-base text-accion underline-offset-4 hover:underline"
          >
            ¿Olvidaste tu contraseña?
          </button>
        </Formulario>

        <div className="mt-5 flex flex-col gap-5">
          <Aviso {...aviso} />

          <Boton variante="contorno" onClick={irARegistro}>
            Crear cuenta
          </Boton>
        </div>
      </Tarjeta>
    </Pagina>
  );
}


export default Login;
