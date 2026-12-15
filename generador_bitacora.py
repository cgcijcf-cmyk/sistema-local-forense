import sqlite3
from docx import Document
import datetime

DB_NAME = "criminalistica_campo.db"

def generar_informe_0000_hrs(fecha_guardia, encargado_entrega, encargado_recibe, guardia_letra):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Extraer todos los servicios de la fecha seleccionada para la bitácora general
    cursor.execute("""
        SELECT s.hora_notificacion, s.lugar_hechos, s.municipio_colonia, s.autoridad_solicitante, 
               s.carpeta_investigacion, s.hecho_delictuoso, s.hora_arribo, s.hora_termino, 
               p.nombre_completo, v.placas
        FROM servicios s
        LEFT JOIN peritos p ON s.id_perito_asignado = p.id_perito
        LEFT JOIN vehiculos v ON s.id_vehiculo_asignado = v.id_vehiculo
        WHERE s.fecha_recepcion = ?
    """, (fecha_guardia,))
    servicios = cursor.fetchall()

    doc = Document()
    
    # Encabezado institucional de control de guardia [cite: 289]
    doc.add_heading('BITÁCORA DE SERVICIOS DE GUARDIA', level=1)
    doc.add_paragraph('Código: I-CC-F003   Versión: 10   Dirección de Dictaminación Pericial\n') [cite: 289]
    
    doc.add_paragraph(f"DIRECTOR DE DICTAMINACIÓN PERICIAL DEL INSTITUTO JALISCIENSE DE CIENCIAS FORENSES.") [cite: 267]
    doc.add_paragraph(f"Presente.-\n\nPor medio del presente se informan las actividades realizadas por el personal del área de Criminalística de Campo, durante la {guardia_letra}, correspondiente a la fecha {fecha_guardia}:\n") [cite: 267]
    
    # Tabla Horizontal de Servicios Completa [cite: 267]
    tabla = doc.add_table(rows=1, cols=8)
    tabla.style = 'Table Grid'
    hdr_cells = tabla.rows[0].cells
    hdr_cells[0].text = 'Hora'
    hdr_cells[1].text = 'Tipo de Servicio y Ubicación'
    hdr_cells[2].text = 'Agencia Solicitante'
    hdr_cells[3].text = 'C.I.'
    hdr_cells[4].text = 'Información Adicional'
    hdr_cells[5].text = 'Arribo/Término'
    hdr_cells[6].text = 'Perito'
    hdr_cells[7].text = 'Vehículo'
    
    for row in servicios:
        row_cells = tabla.add_row().cells
        row_cells[0].text = str(row[0]) # Hora Notif [cite: 267]
        row_cells[1].text = f"{row[1]}, {row[2]}" # Ubicacion [cite: 267]
        row_cells[2].text = str(row[3]) # Autoridad [cite: 267]
        row_cells[3].text = str(row[4]) # C.I. [cite: 267]
        row_cells[4].text = str(row[5]) # Hecho/Detalles [cite: 267]
        row_cells[5].text = f"{row[6]} / {row[7]}" # Tiempos [cite: 267]
        row_cells[6].text = str(row[8]) # Perito [cite: 267]
        row_cells[7].text = str(row[9]) # Unidad [cite: 267]

    # Cuadro de Inventario de Entrega de Guardia [cite: 281, 282]
    doc.add_heading('\nINVENTARIO DE ENTREGA-RECEPCIÓN DE EQUIPO', level=2)
    doc.add_paragraph(
        "SE ENTREGAN 07 RADIOS TRANSMISORES DE LA MARCA XTS 1500 DE MOTOROLA, "
        "1 CÁMARA CANON EOS T6, 03 SELLOS DEL ÁREA Y 02 COJINES; 01 CELULAR MODELO MOTOROLA "
        "CON SU RESPECTIVO CARGADOR, 02 TABLETS MARCA  HUAWEI Y 1 DETECTOR DE METAL 360 SDE DETECTION, UN GPS GARMIN." [cite: 281, 282]
    )
    
    # Firmas de conformidad [cite: 284, 287, 288]
    doc.add_paragraph(f"\n\nATENTAMENTE\nSAN PEDRO TLAQUEPAQUE, JAL.\n\n") [cite: 283]
    tabla_firmas = doc.add_table(rows=2, cols=2)
    tabla_firmas.rows[0].cells[0].text = f"ENTREGA:\n\n\n{encargado_entrega}\nENCARGADO DE LA GUARDIA SALIENTE" [cite: 284, 287]
    tabla_firmas.rows[0].cells[1].text = f"RECIBE:\n\n\n{encargado_recibe}\nENCARGADO DE LA GUARDIA ENTRANTE" [cite: 284, 288]
    
    nombre_out = f"Bitacora_0000_hrs_{fecha_guardia}.docx"
    doc.save(nombre_out)
    conn.close()
    return f"Informe de 00:00 hrs generado con éxito: {nombre_out}"

if __name__ == "__main__":
    print("Módulo de Bitácoras e Informes de 00:00 hrs cargado de manera local.")