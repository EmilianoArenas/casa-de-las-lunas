from app.firebase.connection import db

def crear_residente(datos):
    residente_ref=db.collection("residentes").document()
    
    residente_ref.set({
        "nombre": datos.nombre,
        "apellidos": datos.apellidos,
        "fecha_nacimiento": datos.fecha_nacimiento.isoformat(),
        "gustos": datos.gustos,
        "tipo_sangre": datos.tipo_sangre,
        "enfermedad": datos.enfermedad,
        "padecimientos": datos.padecimientos,
        "fecha_ingreso":datos.fecha_ingreso.isoformat()
    })    
    
    #crear familiar
    familiar_ref=(residente_ref.collection("familiares").document())    
    
    familiar_ref.set({
        "nombre":datos.familiar.nombre,
        "apellidos":datos.familiar.apellidos,
        "telefono":datos.familiar.telefono,
        "ocupacion":datos.familiar.ocupacion,
        "parentesco":datos.familiar.parentesco
    })
    
    #crear medico
    medico_ref=(residente_ref.collection("medicos").document())
    
    medico_ref.set({
        "nombre":datos.medico.nombre,
        "apellidos":datos.medico.apellidos,
        "telefono":datos.medico.telefono,
        "especialidad":datos.medico.especialidad
    })
    
    # crear medicamentos
    for medicamento in datos.medicamentos:

        medicamento_ref = (residente_ref.collection("medicamentos").document())
        
        medicamento_ref.set({
            "nombre": medicamento.nombre,
            "dosis": medicamento.dosis,
            "via": medicamento.via,
            "frecuencia": medicamento.frecuencia,
            "fecha_inicio": medicamento.fecha_inicio.isoformat(),
            "fecha_termino": (medicamento.fecha_termino.isoformat()if medicamento.fecha_termino else None),
            "indicaciones": medicamento.indicaciones,
            "estado": medicamento.estado
        })
    
    
    return residente_ref.id