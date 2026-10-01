from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image)
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet
from pathlib import Path

RUTA_LOGO = (Path(__file__).resolve().parent.parent/ "assets"/ "logo.png")


def calcular_edad(fecha_nacimiento):
    if not fecha_nacimiento:
        return ""

    fecha_nac = datetime.fromisoformat(fecha_nacimiento).date()
    hoy = datetime.now().date()

    edad = hoy.year - fecha_nac.year

    if (hoy.month, hoy.day) < (fecha_nac.month, fecha_nac.day):
        edad -= 1

    return edad

def crear_pdf_reporte(datos):
    
    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=30,
        bottomMargin=30
    )

    estilos = getSampleStyleSheet()

    # nombres de enfermeros ya leidos en obtener_datos_reporte_rango (uid si no esta registrado)
    nombres_enfermeros = datos.get("enfermeros", {})

    def obtener_nombre_enfermero(uid):
        return nombres_enfermeros.get(uid, uid)

    elementos = []
    # COLORES

    azul_claro = HexColor("#A1E3F9")
    azul_muy_claro = HexColor("#EAF8FD")
    azul_texto = HexColor("#123B66")
    gris_borde = HexColor("#B8C2CC")

    # Ancho disponible de la hoja
    ancho_tabla = 532

    # LOGO
  
    logo = Image(
        str(RUTA_LOGO),
        width=90,
        height=90
    )

    logo.hAlign = "CENTER"

    elementos.append(logo)
    elementos.append(Spacer(1, 5))


    # DATOS DEL RESIDENTE
    residente = datos["residente"]

    nombre_completo = (
        f"{residente.get('nombre', '')} "
        f"{residente.get('apellidos', '')}"
    ).strip()

    edad = calcular_edad(
        residente.get("fecha_nacimiento")
    )

    # TITULO

    titulo = Table(
        [[Paragraph("REPORTE DIARIO DEL RESIDENTE",estilos["Title"])]],
        colWidths=[ancho_tabla]
    )

    titulo.setStyle(
        TableStyle([
            ("BACKGROUND",(0, 0),(-1, -1),azul_muy_claro),
            ("BOX",(0, 0),(-1, -1),1,azul_claro),
            ("VALIGN",(0, 0),(-1, -1),"MIDDLE"),
            ("ALIGN",(0, 0),(-1, -1),"CENTER"),
            ("TOPPADDING",(0, 0),(-1, -1),10),
            ("BOTTOMPADDING",(0, 0),(-1, -1),10)
        ])
    )

    elementos.append(titulo)
    elementos.append(Spacer(1, 12))

    # INFORMACIÓN DEL PACIENTE
  
    datos_paciente = [
        [
            Paragraph(f"<b>Paciente:</b><br/>{nombre_completo}",estilos["Normal"]),

            Paragraph(
                f"<b>Enfermedad:</b><br/>"
                f"{residente.get('enfermedad', 'No registrada')}",
                estilos["Normal"]
            )
        ],

        [
            Paragraph(
                f"<b>Edad:</b><br/>{edad} años",
                estilos["Normal"]
            ),

            Paragraph(
                f"<b>Fecha del reporte:</b><br/>{datos['fecha']}",
                estilos["Normal"]
            )
        ]
    ]

    tabla_paciente = Table(
        datos_paciente,
        colWidths=[
            ancho_tabla / 2,
            ancho_tabla / 2
        ]
    )

    tabla_paciente.setStyle(
        TableStyle([
            ("BACKGROUND",(0, 0),(-1, -1),azul_muy_claro),
            ("BOX",(0, 0),(-1, -1),1,azul_claro),
            ("INNERGRID",(0, 0),(-1, -1),0.5,azul_claro),
            ("VALIGN",(0, 0),(-1, -1),"MIDDLE"),
            ("LEFTPADDING",(0, 0),(-1, -1),12),
            ("RIGHTPADDING",(0, 0),(-1, -1),12),
            ("TOPPADDING",(0, 0),(-1, -1),8),
            ("BOTTOMPADDING",(0, 0),(-1, -1),8)
        ])
    )

    elementos.append(tabla_paciente)
    elementos.append(Spacer(1, 18))

    # MEDICAMENTOS

    encabezado_medicamentos = Table(
        [
            [
                Paragraph(
                    "<b>Medicamentos administrados</b>",
                    estilos["Heading2"]
                )
            ]
        ],
        colWidths=[ancho_tabla]
    )

    encabezado_medicamentos.setStyle(
        TableStyle([
            ("BACKGROUND",(0, 0),(-1, -1),azul_claro),
            ("BOX",(0, 0),(-1, -1),1,azul_claro),
            ("LEFTPADDING",(0, 0),(-1, -1),12),
            ("TOPPADDING",(0, 0),(-1, -1),6),
            ("BOTTOMPADDING",(0, 0),(-1, -1),6)
        ])
    )

    elementos.append(encabezado_medicamentos)

    medicamentos = datos.get("medicamentos", [])

    if medicamentos:

        tabla = [
            [
                "Medicamento",
                "Dosis",
                "Vía",
                "Hora",
                "Enfermero",
                "Estado",
                "Observaciones"
            ]
        ]

        for medicamento in medicamentos:

            hora = medicamento.get("fecha_hora", "")

            if "T" in hora:
                hora = hora.split("T")[1][:5]

            tabla.append([
                medicamento.get("nombre", ""),
                medicamento.get("dosis", ""),
                medicamento.get("via", ""),
                hora,
                obtener_nombre_enfermero(
                    medicamento.get("id_enfermero", "")
                ),
                medicamento.get("estado", ""),
                medicamento.get("observaciones", "")
            ])

        tabla_pdf = Table(
            tabla,
            colWidths=[80,50,40,45,105,65,147],
            repeatRows=1
        )

        tabla_pdf.setStyle(
            TableStyle([
                ("BACKGROUND",(0, 0),(-1, 0),azul_muy_claro),
                ("GRID",(0, 0),(-1, -1),0.5,gris_borde),
                ("FONTNAME",(0, 0),(-1, 0),"Helvetica-Bold"),
                ("FONTNAME",(0, 1),(-1, -1),"Helvetica")
                ,("FONTSIZE",(0, 0),(-1, -1),9),
                ("ALIGN",(0, 0),(-1, -1),"CENTER"),
                ("VALIGN",(0, 0),(-1, -1),"MIDDLE"),
                ("LEFTPADDING",(0, 0),(-1, -1),5),
                ("RIGHTPADDING",(0, 0),(-1, -1),5),
                ("TOPPADDING",(0, 0),(-1, -1),6),
                ("BOTTOMPADDING",(0, 0),(-1, -1),6)
            ])
        )

        elementos.append(tabla_pdf)

    else:

        elementos.append(
            Paragraph(
                "No se registraron medicamentos administrados este día.",
                estilos["Normal"]
            )
        )

    elementos.append(Spacer(1, 18))

    # DATOS DE SALUD


    encabezado_salud = Table(
        [[Paragraph("<b>Datos de salud</b>",estilos["Heading2"])]],
        colWidths=[ancho_tabla]
    )

    encabezado_salud.setStyle(
        TableStyle([
            ("BACKGROUND",(0, 0),(-1, -1),azul_claro),
            ("BOX",(0, 0),(-1, -1),1,azul_claro),
            ("LEFTPADDING",(0, 0),(-1, -1),12),
            ("TOPPADDING",(0, 0),(-1, -1),6),
            ("BOTTOMPADDING",(0, 0),(-1, -1),6)
        ])
    )

    elementos.append(encabezado_salud)

    salud = datos.get("salud", [])

    if salud:

        tabla_salud = [
            [
                "Hora",
                "Frecuencia\ncardiaca",
                "Frecuencia\nrespiratoria",
                "Glucosa",
                "Saturación",
                "Temperatura",
                "Tensión\narterial",
                "Turno",
                "Enfermero"
            ]
        ]

        for registro in salud:

            hora = registro.get("fecha_hora", "")

            if "T" in hora:
                hora = hora.split("T")[1][:5]

            tabla_salud.append([
                hora,
                registro.get("frecuencia_cardiaca", ""),
                registro.get("frecuencia_respiratoria", ""),
                registro.get("glucosa", ""),
                registro.get("saturacion_oxigeno", ""),
                registro.get("temperatura", ""),
                registro.get("tension_arterial", ""),
                registro.get("turno", ""),
                obtener_nombre_enfermero(
                    registro.get("id_enfermero", "")
                )
            ])

        tabla_pdf = Table(
            tabla_salud,
            colWidths=[40,62,70,50,52,55,70,35,78],
            repeatRows=1
        )

        tabla_pdf.setStyle(
            TableStyle([
                ("BACKGROUND",(0, 0),(-1, 0),azul_muy_claro),
                ("GRID",(0, 0),(-1, -1), 0.5,gris_borde),
                ("FONTNAME",(0, 0),(-1, 0),"Helvetica-Bold"),
                ("FONTSIZE",(0, 0),(-1, -1),7.5),
                ("ALIGN",(0, 0),(-1, -1),"CENTER"),
                ("VALIGN",(0, 0),(-1, -1),"MIDDLE"),
                ("LEFTPADDING",(0, 0),(-1, -1),4),
                ("RIGHTPADDING",(0, 0),(-1, -1),4),
                ("TOPPADDING",(0, 0),(-1, -1),5),
                ("BOTTOMPADDING",(0, 0),(-1, -1),5)
            ])
        )

        elementos.append(tabla_pdf)

    else:

        elementos.append(Paragraph("No se registraron datos de salud este día.",estilos["Normal"]))

    elementos.append(Spacer(1, 18))

    # EGRESOS
    

    encabezado_egresos = Table(
        [
            [Paragraph("<b>Egresos</b>",estilos["Heading2"])]
        ],
        colWidths=[ancho_tabla]
    )

    encabezado_egresos.setStyle(
        TableStyle([
            ("BACKGROUND",(0, 0),(-1, -1),azul_claro),
            ("BOX",(0, 0),(-1, -1),1,azul_claro),
            ("LEFTPADDING",(0, 0),(-1, -1),12),
            ("TOPPADDING",(0, 0),(-1, -1),6),
            ("BOTTOMPADDING",(0, 0),(-1, -1),6)
        ])
    )

    elementos.append(encabezado_egresos)

    egresos = datos.get("egresos", [])

    if egresos:

        tabla_egresos = [
            [
                "Hora",
                "Orina",
                "Heces",
                "Vómito",
                "Turno",
                "Enfermero"
            ]
        ]

        for registro in egresos:

            hora = registro.get("fecha_hora", "")

            if "T" in hora:
                hora = hora.split("T")[1][:5]

            tabla_egresos.append([
                hora,
                registro.get("orina", ""),
                registro.get("heces", ""),
                registro.get("vomito", ""),
                registro.get("turno", ""),
                obtener_nombre_enfermero(
                    registro.get("id_enfermero", "")
                )
            ])

        tabla_pdf = Table(
            tabla_egresos,
            colWidths=[50,80,80,80,90,152],
            repeatRows=1
        )

        tabla_pdf.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0),(-1, 0), azul_muy_claro),
                ("GRID",(0, 0),(-1, -1),0.5,gris_borde),
                ("FONTNAME",(0, 0),(-1, 0),"Helvetica-Bold"),
                ("FONTSIZE",(0, 0),(-1, -1),9),
                ("ALIGN",(0, 0),(-1, -1),"CENTER"),
                ("VALIGN",(0, 0),(-1, -1), "MIDDLE"),
                ("LEFTPADDING",(0, 0),(-1, -1),5),
                ("RIGHTPADDING",(0, 0),(-1, -1),5),
                ("TOPPADDING",(0, 0),(-1, -1),6),
                ("BOTTOMPADDING",(0, 0),(-1, -1),6)
            ])
        )

        elementos.append(tabla_pdf)
    else:
        elementos.append(
            Paragraph("No se registraron egresos este día.",estilos["Normal"])
        )

    documento.build(elementos)

    buffer.seek(0)

    return buffer