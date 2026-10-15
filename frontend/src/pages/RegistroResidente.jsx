import { useState } from "react";
import { auth } from "../firebase/config";
import {
  AreaTexto, Aviso, Bloque, Boton, Campo, Confirmacion, DatoResumen, Formulario, Icono, Pagina, Rejilla, Selector,
  Subtitulo, Tarjeta
} from "../components/ui";
import { API } from "../config";

// el backend calcula la proxima toma con "Cada N horas": con texto libre ("c/8h") no se calculaba
const FRECUENCIAS = ["Cada 4 horas", "Cada 6 horas", "Cada 8 horas", "Cada 12 horas", "Cada 24 horas", "Cada 48 horas"];
const SOLO_SI_SE_NECESITA = "Solo si se necesita";

function RegistroResidente({ regresar }) {

  const [nombre, setNombre] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [fechaNacimiento, setFechaNacimiento] = useState("");
  const [gustos, setGustos] = useState("");
  const [tipoSangre, setTipoSangre] = useState("");
  const [enfermedad, setEnfermedad] = useState("");
  const [padecimientos, setPadecimientos] = useState("");
  const [fechaIngreso,setFechaIngreso]=useState("");

  const [familiarNombre, setFamiliarNombre] = useState("");
  const [familiarApellidos, setFamiliarApellidos] = useState("");
  const [familiarTelefono, setFamiliarTelefono] = useState("");
  const [familiarOcupacion, setFamiliarOcupacion] = useState("");
  const [familiarParentesco, setFamiliarParentesco] = useState("");

  const [medicoNombre, setMedicoNombre] = useState("");
  const [medicoApellidos, setMedicoApellidos] = useState("");
  const [medicoTelefono, setMedicoTelefono] = useState("");
  const [medicoEspecialidad, setMedicoEspecialidad] = useState("");

  const [medicamentos, setMedicamentos] = useState([
  {
    nombre: "",
    dosis: "",
    via: "",
    frecuencia: "",
    fecha_inicio: "",
    fecha_termino: "",
    indicaciones: "",
    estado: "Activo"
  }
]);


  const [aviso, setAviso] = useState(null);
  const [confirmar, setConfirmar] = useState(false);
  const [guardando, setGuardando] = useState(false);

  function agregarMedicamento() {
  setMedicamentos([
    ...medicamentos,
    {
      nombre: "",
      dosis: "",
      via: "",
      frecuencia: "",
      fecha_inicio: "",
      fecha_termino: "",
      indicaciones: "",
      estado: "Activo"
    }
  ]);
}

function eliminarMedicamento(index) {
  const nuevosMedicamentos = medicamentos.filter(
    (_, i) => i !== index
  );

  setMedicamentos(nuevosMedicamentos);
}

function actualizarMedicamento(index, campo, valor) {
  const nuevosMedicamentos = [...medicamentos];

  nuevosMedicamentos[index][campo] = valor;

  setMedicamentos(nuevosMedicamentos);
}

  async function registrarResidente() {
    setAviso(null);
    setGuardando(true);

    try {
      const usuario = auth.currentUser;

      if (!usuario) {
        setAviso({ tipo: "error", texto: "No hay una sesión iniciada." });
        return;
      }

      const token = await usuario.getIdToken();

      const respuesta = await fetch(`${API}/residentes`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({
          nombre,
          apellidos,
          fecha_nacimiento: fechaNacimiento,
          gustos,
          tipo_sangre: tipoSangre,
          enfermedad,
          padecimientos,
          fecha_ingreso: fechaIngreso,

          familiar: {
            nombre: familiarNombre,
            apellidos: familiarApellidos,
            telefono: familiarTelefono,
            ocupacion: familiarOcupacion,
            parentesco: familiarParentesco
          },

          medico: {
            nombre: medicoNombre,
            apellidos: medicoApellidos,
            telefono: medicoTelefono,
            especialidad: medicoEspecialidad
          },
          medicamentos: medicamentos.map((medicamento) => ({
            nombre: medicamento.nombre,
            dosis: medicamento.dosis,
            via: medicamento.via,
            frecuencia: medicamento.frecuencia,
            fecha_inicio: medicamento.fecha_inicio,
            fecha_termino: medicamento.fecha_termino || null,
            indicaciones: medicamento.indicaciones,
            estado: medicamento.estado
          }))
        })
      });

      const datos = await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(datos.detail || "Error al registrar residente.");
      }

      setAviso({ tipo: "exito", texto: `${nombre} ${apellidos} quedó registrado correctamente.` });

      setNombre("");
      setApellidos("");
      setFechaNacimiento("");
      setGustos("");
      setTipoSangre("");
      setEnfermedad("");
      setPadecimientos("");
      setFechaIngreso("");

      setFamiliarNombre("");
      setFamiliarApellidos("");
      setFamiliarTelefono("");
      setFamiliarOcupacion("");
      setFamiliarParentesco("");

      setMedicoNombre("");
      setMedicoApellidos("");
      setMedicoTelefono("");
      setMedicoEspecialidad("");

      setMedicamentos([
      {
        nombre: "",
        dosis: "",
        via: "",
        frecuencia: "",
        fecha_inicio: "",
        fecha_termino: "",
        indicaciones: "",
        estado: "Activo"
      }
    ]);

    } catch (error) {
      console.error(error);
      setAviso({ tipo: "error", texto: error.message });
    } finally {
      setGuardando(false);
      setConfirmar(false);
    }
  }

  return (
    <Pagina
      titulo="Registrar residente"
      subtitulo="Completa los datos del residente, su familiar, su médico y sus medicamentos."
      ancho="max-w-4xl"
      accion={{ texto: "Regresar", alPulsar: regresar }}
    >
      <Tarjeta>
        <Formulario
          onSubmit={(e) => {
            e.preventDefault();
            setAviso(null);
            setConfirmar(true);
          }}
        >

          <Subtitulo>👵 Datos del residente</Subtitulo>
          <Rejilla>
            <Campo etiqueta="Nombre" type="text" placeholder="Nombre" value={nombre}
              onChange={(e) => setNombre(e.target.value)} required
            />
            <Campo etiqueta="Apellidos" type="text" placeholder="Apellidos" value={apellidos}
              onChange={(e) => setApellidos(e.target.value)} required
            />
            <Campo etiqueta="Fecha de nacimiento" type="date" value={fechaNacimiento}
              onChange={(e) => setFechaNacimiento(e.target.value)} required
            />
            <Campo etiqueta="Fecha de ingreso" type="date" value={fechaIngreso}
              onChange={(e) => setFechaIngreso(e.target.value)} required
            />
            <Campo etiqueta="Tipo de sangre" type="text" placeholder="Ej. O+" value={tipoSangre}
              onChange={(e) => setTipoSangre(e.target.value)} required
            />
            <Campo etiqueta="Enfermedades" type="text" placeholder="Enfermedades" value={enfermedad}
              onChange={(e) => setEnfermedad(e.target.value)} required
            />
            <AreaTexto etiqueta="Padecimientos" rows={4} placeholder="Escribe los padecimientos del residente"
              value={padecimientos} className="md:col-span-2"
              onChange={(e) => setPadecimientos(e.target.value)} required
            />
            <Campo etiqueta="Gustos" type="text" placeholder="Gustos" value={gustos}
              className="md:col-span-2"
              onChange={(e) => setGustos(e.target.value)} required
            />
          </Rejilla>

          <Subtitulo>👨‍👩‍👧 Datos del familiar</Subtitulo>
          <Rejilla>
            <Campo etiqueta="Nombre" type="text" placeholder="Nombre del familiar" value={familiarNombre}
              onChange={(e) => setFamiliarNombre(e.target.value)} required
            />
            <Campo etiqueta="Apellidos" type="text" placeholder="Apellidos del familiar" value={familiarApellidos}
              onChange={(e) => setFamiliarApellidos(e.target.value)} required
            />
            <Campo etiqueta="Teléfono" type="tel" placeholder="Teléfono" value={familiarTelefono}
              onChange={(e) => setFamiliarTelefono(e.target.value)} required
            />
            <Campo etiqueta="Ocupación" type="text" placeholder="Ocupación" value={familiarOcupacion}
              onChange={(e) => setFamiliarOcupacion(e.target.value)} required
            />
            <Campo etiqueta="Parentesco" type="text" placeholder="Parentesco" value={familiarParentesco}
              onChange={(e) => setFamiliarParentesco(e.target.value)} required
            />
          </Rejilla>

          <Subtitulo>🩺 Datos del médico</Subtitulo>
          <Rejilla>
            <Campo etiqueta="Nombre" type="text" placeholder="Nombre del médico" value={medicoNombre}
              onChange={(e) => setMedicoNombre(e.target.value)} required
            />
            <Campo etiqueta="Apellidos" type="text" placeholder="Apellidos del médico" value={medicoApellidos}
              onChange={(e) => setMedicoApellidos(e.target.value)} required
            />
            <Campo etiqueta="Teléfono" type="tel" placeholder="Teléfono" value={medicoTelefono}
              onChange={(e) => setMedicoTelefono(e.target.value)} required
            />
            <Campo etiqueta="Especialidad" type="text" placeholder="Especialidad" value={medicoEspecialidad}
              onChange={(e) => setMedicoEspecialidad(e.target.value)} required
            />
          </Rejilla>

          <Subtitulo>💊 Medicamentos</Subtitulo>
          {medicamentos.map((medicamento, index) => (
            <Bloque key={index} className="flex flex-col gap-5" retraso={Math.min(index, 6) * 70}>
              <div className="flex items-center justify-between gap-4">
                <h4 className="font-titulo text-lg font-bold">Medicamento {index + 1}</h4>
                {medicamentos.length > 1 && (
                  <Boton variante="contorno" className="px-4! py-2!" onClick={() => eliminarMedicamento(index)}>
                    Eliminar
                  </Boton>
                )}
              </div>

              <Rejilla>
                <Campo etiqueta="Nombre del medicamento" type="text" placeholder="Nombre del medicamento"
                  value={medicamento.nombre}
                  onChange={(e) => actualizarMedicamento(index, "nombre", e.target.value)}
                  required
                />
                <Campo etiqueta="Dosis" type="text" placeholder="Ej. 500 mg" value={medicamento.dosis}
                  onChange={(e) => actualizarMedicamento(index, "dosis", e.target.value)}
                  required
                />

                <Selector etiqueta="Vía de administración" value={medicamento.via}
                  onChange={(e) => actualizarMedicamento(index, "via", e.target.value)}
                  required
                >
                  <option value="">Selecciona una vía</option>
                  <option value="Oral">Oral</option>
                  <option value="Subcutánea">Subcutánea</option>
                  <option value="Intramuscular">Intramuscular</option>
                  <option value="Intravenosa">Intravenosa</option>
                  <option value="Tópica">Tópica</option>
                  <option value="Oftálmica">Oftálmica</option>
                  <option value="Ótica">Ótica</option>
                  <option value="Nasal">Nasal</option>
                </Selector>

                <Selector etiqueta="Frecuencia" value={medicamento.frecuencia}
                  onChange={(e) => actualizarMedicamento(index, "frecuencia", e.target.value)}
                  required
                >
                  <option value="">Selecciona la frecuencia</option>
                  {FRECUENCIAS.map((frecuencia) => (
                    <option key={frecuencia} value={frecuencia}>{frecuencia}</option>
                  ))}
                  <option value={SOLO_SI_SE_NECESITA}>{SOLO_SI_SE_NECESITA} (sin horario)</option>
                </Selector>

                <Campo etiqueta="Fecha de inicio" type="date" value={medicamento.fecha_inicio}
                  onChange={(e) => actualizarMedicamento(index, "fecha_inicio", e.target.value)}
                  required
                />

                <Campo etiqueta="Fecha de término" type="date" value={medicamento.fecha_termino}
                  onChange={(e) => actualizarMedicamento(index, "fecha_termino", e.target.value)}
                />

                <Campo etiqueta="Indicaciones" type="text" placeholder="Indicaciones del médico"
                  value={medicamento.indicaciones}
                  onChange={(e) => actualizarMedicamento(index, "indicaciones", e.target.value)}
                  required
                />

                <Selector etiqueta="Estado" value={medicamento.estado}
                  onChange={(e) => actualizarMedicamento(index, "estado", e.target.value)}
                  required
                >
                  <option value="Activo">Activo</option>
                  <option value="Suspendido">Suspendido</option>
                  <option value="Terminado">Terminado</option>
                </Selector>
              </Rejilla>
            </Bloque>
          ))}

          <Boton variante="contorno" onClick={agregarMedicamento}>
            <Icono nombre="mas" className="h-5 w-5" />
            Agregar medicamento
          </Boton>

          <Aviso {...aviso} />

          <Boton type="submit">Revisar y registrar</Boton>

        </Formulario>
      </Tarjeta>

      {confirmar && (
        <Confirmacion
          titulo="Confirmar registro"
          pregunta={`¿Registrar a ${nombre} ${apellidos} con ${medicamentos.length} medicamento${medicamentos.length === 1 ? "" : "s"}?`}
          guardando={guardando}
          alCancelar={() => setConfirmar(false)}
          alConfirmar={registrarResidente}
        >
          <DatoResumen etiqueta="Residente" valor={`${nombre} ${apellidos}`} />
          <DatoResumen etiqueta="Fecha de nacimiento" valor={fechaNacimiento} />
          <DatoResumen etiqueta="Familiar" valor={`${familiarNombre} ${familiarApellidos} · ${familiarTelefono}`} />
          <DatoResumen etiqueta="Médico" valor={`${medicoNombre} ${medicoApellidos} · ${medicoTelefono}`} />
          <DatoResumen
            etiqueta="Medicamentos"
            valor={medicamentos.map((m) => `${m.nombre} ${m.dosis} (${m.frecuencia.toLowerCase()})`).join(", ")}
            ancho
          />
        </Confirmacion>
      )}
    </Pagina>
  );
}

export default RegistroResidente;
