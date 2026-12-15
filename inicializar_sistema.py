import sqlite3

def crear_base_datos_institucional(db_name="criminalistica_campo.db"):
    conexion = sqlite3.connect(db_name)
    cursor = conexion.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. TABLA DE PERITOS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS peritos (
        id_perito INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_completo TEXT NOT NULL,
        gafete TEXT UNIQUE NOT NULL,
        guardia TEXT NOT NULL -- Guardia A, Guardia B, Guardia C
    );
    """)

    # 2. TABLA DE VEHÍCULOS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS vehiculos (
        id_vehiculo INTEGER PRIMARY KEY AUTOINCREMENT,
        placas TEXT UNIQUE NOT NULL,
        marca_modelo TEXT NOT NULL,
        estatus TEXT DEFAULT 'Disponible'
    );
    """)

    # 3. TABLA DE SERVICIOS / SOLICITUDES (Estructura basada en Datos Generales y Bitácora)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS servicios (
        id_servicio INTEGER PRIMARY KEY AUTOINCREMENT,
        oficio_solicitud TEXT UNIQUE NOT NULL,
        carpeta_investigacion TEXT NOT NULL,
        autoridad_solicitante TEXT NOT NULL,
        hecho_delictuoso TEXT NOT NULL,
        lugar_hechos TEXT NOT NULL,
        municipio_colonia TEXT NOT NULL,
        coordenadas_gps TEXT,
        fecha_recepcion TEXT NOT NULL,
        hora_notificacion TEXT NOT NULL,
        hora_arribo TEXT,
        hora_termino TEXT,
        condiciones_climaticas TEXT,
        iluminacion TEXT,
        narracion_hechos TEXT,
        metodo_busqueda TEXT, -- Ejemplo: Franjas, Cuadrículas
        tipo_escena TEXT,     -- Abierta, Cerrada, Mixta
        estatus_operativo TEXT DEFAULT 'Asignado', -- Asignado, En Campo, Concluido
        id_perito_asignado INTEGER,
        id_vehiculo_asignado INTEGER,
        FOREIGN KEY (id_perito_asignado) REFERENCES peritos(id_perito),
        FOREIGN KEY (id_vehiculo_asignado) REFERENCES vehiculos(id_vehiculo)
    );
    """)

    # 4. TABLA DE INDICIOS (Estructura idéntica al cuadro de indicios del IJCF)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS indicios (
        id_indicio INTEGER PRIMARY KEY AUTOINCREMENT,
        id_servicio INTEGER NOT NULL,
        numero_indicador TEXT NOT NULL, -- 1, 2, A, B
        tipo_indicio TEXT NOT NULL,     -- Balístico, Físico, Biológico
        descripcion TEXT NOT NULL,
        ubicacion_exacta TEXT NOT NULL,
        tecnica_recoleccion TEXT,
        embalaje TEXT,
        destino TEXT DEFAULT 'Lab. IJCF',
        FOREIGN KEY (id_servicio) REFERENCES servicios(id_servicio) ON DELETE CASCADE
    );
    """)

    # 5. TABLA DE CADÁVERES (Para cumplir con la Sección V del dictamen)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cadaveres (
        id_cadaver INTEGER PRIMARY KEY AUTOINCREMENT,
        id_servicio INTEGER NOT NULL,
        nombre_victima TEXT DEFAULT 'PFSI', -- Persona Fallecida Sin Identificar
        edad_aproximada TEXT,
        id_cincho TEXT,
        fijación_cabeza_cadera TEXT,
        posicion_cuerpo TEXT,
        lesiones_visibles TEXT,
        FOREIGN KEY (id_servicio) REFERENCES servicios(id_servicio) ON DELETE CASCADE
    );
    """)

    conexion.commit()
    conexion.close()
    print("🚀 BASE DE DATOS IJCF-COMPLIANT INICIALIZADA CORRECTAMENTE.")

if __name__ == "__main__":
    crear_base_datos_institucional()