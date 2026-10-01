from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth
import zipfile
from io import BytesIO
from datetime import datetime
from urllib.parse import unquote

from app.firebase.connection import db
from app.services.reportes import obtener_datos_reporte_rango
from app.services.generador_pdf import crear_pdf_reporte

router = APIRouter()
security = HTTPBearer()


def verificar_dueno(credentials):
    #los reportes tienen datos medicos: solo el dueno puede generarlos
    try:
        uid = firebase_auth.verify_id_token(credentials.credentials)["uid"]
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")

    if not db.collection("dueno").document(uid).get().exists:
        raise HTTPException(status_code=403, detail="Solo el dueño puede generar reportes")


@router.get("/reportes/generar")
def generar_reporte(nombre_paciente: str,fecha_inicio: str,fecha_fin: str,credentials: HTTPAuthorizationCredentials = Depends(security)):

    verificar_dueno(credentials)

    nombre_paciente = unquote(nombre_paciente).strip()
    residentes = db.collection("residentes").stream()
    residente_encontrado = None

    for residente in residentes:
        datos = residente.to_dict()
        nombre_completo = (f"{datos.get('nombre', '')} "f"{datos.get('apellidos', '')}").strip()

        if nombre_completo.lower() == nombre_paciente.lower():
            residente_encontrado = residente
            break

    if residente_encontrado is None:
        raise HTTPException(
            status_code=404,
            detail="No se encontró el paciente."
        )

    residente_id = residente_encontrado.id

    try:
        inicio = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
        fin = datetime.strptime(fecha_fin, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Las fechas deben tener el formato AAAA-MM-DD."
        )

    if inicio > fin:
        raise HTTPException(
            status_code=400,
            detail="La fecha inicial no puede ser posterior a la fecha final."
        )

    # todos los dias se leen de una sola vez
    reportes = obtener_datos_reporte_rango(residente_id, inicio.isoformat(), fin.isoformat())

    if inicio == fin:

        pdf = crear_pdf_reporte(reportes[inicio.isoformat()])

        nombre_archivo = (
            f"reporte_{nombre_paciente.replace(' ', '_')}_"
            f"{fecha_inicio}.pdf"
        )

        return StreamingResponse(
            pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="{nombre_archivo}"'
            }
        )

    archivo_zip = BytesIO()

    with zipfile.ZipFile(
        archivo_zip,
        "w",
        zipfile.ZIP_DEFLATED
    ) as zip_file:

        for fecha, datos in reportes.items():
            pdf = crear_pdf_reporte(datos)

            nombre_pdf = (
                f"reporte_{nombre_paciente.replace(' ', '_')}_"
                f"{fecha}.pdf"
            )

            zip_file.writestr(
                nombre_pdf,
                pdf.getvalue()
            )

    archivo_zip.seek(0)

    nombre_zip = (
        f"reportes_{nombre_paciente.replace(' ', '_')}_"
        f"{fecha_inicio}_a_{fecha_fin}.zip"
    )

    return StreamingResponse(
        archivo_zip,
        media_type="application/zip",
        headers={
            "Content-Disposition":
                f'attachment; filename="{nombre_zip}"'
        }
    )
