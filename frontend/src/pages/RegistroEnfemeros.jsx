import { useState } from "react";
import { createUserWithEmailAndPassword } from "firebase/auth";

import { auth } from "../firebase/config";
import { Aviso, Boton, Campo, Formulario, Pagina, Rejilla, Tarjeta } from "../components/ui";
import { API } from "../config";


function RegistroEnfermero({ irALogin }) {

  const [nombre, setNombre] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [fecha_nacimiento, setfechaNacimiento] = useState("");
  const [telefono, setTelefono] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [aviso, setAviso] = useState(null);
  const [cargando, setCargando] = useState(false);

  async function registrarEnfermero(e) {
    e.preventDefault();
    setAviso(null);
    setCargando(true);
    try {

      const resultado =
        await createUserWithEmailAndPassword(
          auth,
          email,
          password
        );

      const token =await resultado.user.getIdToken();

      const respuesta = await fetch(
        `${API}/RegistroEnfermero`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`
          },

          body: JSON.stringify({
            nombre: nombre,
            apellidos: apellidos,
            fecha_nacimiento: fecha_nacimiento,
            telefono: telefono
          })
        }
      );


      const datos = await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(datos.detail || "Error al registrar enfermero");
      }


      setAviso({ tipo: "exito", texto: "Cuenta creada correctamente. Ya puedes iniciar sesión." });

      setNombre("");
      setApellidos("");
      setfechaNacimiento("");
      setTelefono("");
      setEmail("");
      setPassword("");


    } catch (error) {
      console.error(error);

      if (error.code ==="auth/email-already-in-use") {
        setAviso({ tipo: "error", texto: "Este correo ya está registrado." });

      } else if (error.code ==="auth/weak-password") {
        setAviso({ tipo: "error", texto: "La contraseña debe tener al menos 6 caracteres." });

      } else if (error.code ==="auth/invalid-email") {
        setAviso({ tipo: "error", texto: "El correo no es válido." });
      } else {
        setAviso({ tipo: "error", texto: error.message });
      }
    } finally {
      setCargando(false);
    }
  }


  return (
    <Pagina
      titulo="Crear cuenta"
      subtitulo="Registro de personal de enfermería."
      ancho="max-w-2xl"
      accion={{ texto: "Ya tengo cuenta", alPulsar: irALogin }}
    >
      <Tarjeta>
        <Formulario onSubmit={registrarEnfermero}>
          <Rejilla>
            <Campo
              etiqueta="Nombre"
              type="text"
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
              placeholder="Ingresa tu nombre"
              required
            />

            <Campo
              etiqueta="Apellidos"
              type="text"
              value={apellidos}
              onChange={(e) => setApellidos(e.target.value)}
              placeholder="Ingresa tus apellidos"
              required
            />

            <Campo
              etiqueta="Fecha de nacimiento"
              type="date"
              value={fecha_nacimiento}
              onChange={(e) => setfechaNacimiento(e.target.value)}
              required
            />

            <Campo
              etiqueta="Teléfono"
              type="tel"
              value={telefono}
              onChange={(e) => setTelefono(e.target.value)}
              placeholder="Ingresa tu número de teléfono"
              required
            />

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
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Ingresa tu contraseña"
              required
            />
          </Rejilla>

          <Aviso {...aviso} />

          <Boton type="submit" disabled={cargando}>{cargando ? "Creando cuenta..." : "Crear cuenta"}</Boton>
        </Formulario>
      </Tarjeta>
    </Pagina>
  );
}


export default RegistroEnfermero;
