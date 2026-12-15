import sys
import sqlite3
import datetime
import subprocess
import requests
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QLineEdit, QComboBox, 
                            QPushButton, QTabWidget, QMessageBox, 
                            QTableWidget, QTableWidgetItem, QHeaderView)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
 
DB_NAME = "criminalistica_campo.db"
TOKEN_TELEGRAM = "8691344736:AAG_oZvFIg0EUlJF6rjSs2YHwdx_4WBJjF4"
 
# --- AYUDANTE PARA BOTÓN DE LIBERACIÓN ---
class TelegramListener(QThread):
    servicio_liberado = pyqtSignal()
 
    def run(self):
        last_update_id = 0
        while True:
            url = f"https://api.telegram.org/bot{TOKEN_TELEGRAM}/getUpdates?offset={last_update_id + 1}"
            try:
                resp = requests.get(url, timeout=10).json()
                if resp.get("result"):
                    for update in resp["result"]:
                        last_update_id = update["update_id"]
                        if "callback_query" in update:
                            data = update["callback_query"]["data"]
                            if data.startswith("liberar_"):
                                oficio = data.split("_")[1]
                                self.ejecutar_liberacion_db(oficio)
            except: pass
            self.sleep(2)
 
    def ejecutar_liberacion_db(self, oficio):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id_perito_asignado, id_vehiculo_asignado FROM servicios WHERE oficio_solicitud = ?", (oficio,))
        res = cursor.fetchone()
        if res:
            # --- ADICIÓN: Reseteamos orden_rol a 0 al liberar ---
            cursor.execute("UPDATE peritos SET estatus = 'Disponible', orden_rol = 0 WHERE id_perito = ?", (res[0],))
            cursor.execute("UPDATE vehiculos SET estatus = 'Disponible' WHERE id_vehiculo = ?", (res[1],))
            cursor.execute("DELETE FROM servicios WHERE oficio_solicitud = ?", (oficio,))
            conn.commit()
            self.servicio_liberado.emit()
        conn.close()
 
def inicializar_base_datos():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE peritos ADD COLUMN estatus TEXT DEFAULT 'Disponible'")
        cursor.execute("ALTER TABLE peritos ADD COLUMN orden_rol INTEGER DEFAULT 0")
    except sqlite3.OperationalError: pass
    try:
        cursor.execute("ALTER TABLE peritos ADD COLUMN telegram_id TEXT DEFAULT ''")
    except sqlite3.OperationalError: pass
    conn.commit()
    conn.close()
 
class VentanaBaseLaboratorio(QMainWindow):
    def __init__(self):
        super().__init__()
        inicializar_base_datos()
        
        self.setWindowTitle("IJCF - Laboratorio de Criminalística de Campo (Despacho + Alertas)")
        self.resize(1150, 750)
        self.setStyleSheet("""
            QMainWindow { background-color: #F0F0F0; } 
            QTabWidget::pane { background-color: #F0F0F0; border: 1px solid #CCCCCC; }
            QWidget { font-size: 12px; }
            QTableWidget { background-color: white; gridline-color: #E0E0E0; }
        """)
        
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self.tab_asignacion = QWidget()
        self.tab_recursos = QWidget()
        self.tabs.addTab(self.tab_asignacion, "Asignación de Servicios")
        self.tabs.addTab(self.tab_recursos, "Alta de Vehículos y Peritos")
        
        self.crear_pestana_asignacion()
        self.crear_pestana_recursos()
        self.actualizar_combos_y_tablas()
 
        self.listener = TelegramListener()
        self.listener.servicio_liberado.connect(self.actualizar_combos_y_tablas)
        self.listener.start()
 
    def crear_pestana_asignacion(self):
        layout_principal = QHBoxLayout()
        form_layout = QVBoxLayout()
        form_layout.addWidget(QLabel("### RECEPCIÓN DE SOLICITUD (MINISTERIO PÚBLICO) ###"))
        form_layout.addWidget(QLabel("Número de Oficio:"))
        self.input_oficio = QLineEdit()
        form_layout.addWidget(self.input_oficio)
        form_layout.addWidget(QLabel("Carpeta de Investigación (C.I.):"))
        self.input_ci = QLineEdit()
        form_layout.addWidget(self.input_ci)
        form_layout.addWidget(QLabel("Agencia / Autoridad Solicitante:"))
        self.input_autoridad = QLineEdit("Homicidios intencionales")
        form_layout.addWidget(self.input_autoridad)
        form_layout.addWidget(QLabel("Tipo de Hecho (Delito):"))
        self.input_hecho = QLineEdit()
        form_layout.addWidget(self.input_hecho)
        form_layout.addWidget(QLabel("Lugar de los Hechos (Calle y Número):"))
        self.input_lugar = QLineEdit()
        form_layout.addWidget(self.input_lugar)
        form_layout.addWidget(QLabel("Municipio / Colonia:"))
        self.input_mun_col = QLineEdit()
        form_layout.addWidget(self.input_mun_col)
        form_layout.addWidget(QLabel("Perito de Guardia Asignado (Sugerido al frente):"))
        self.combo_peritos = QComboBox()
        form_layout.addWidget(self.combo_peritos)
        form_layout.addWidget(QLabel("Unidad Vehicular Oficial:"))
        self.combo_vehiculos = QComboBox()
        form_layout.addWidget(self.combo_vehiculos)
        self.btn_asignar = QPushButton("Despachar Servicio a Campo")
        self.btn_asignar.setStyleSheet("background-color: #A32222; color: white; font-weight: bold; padding: 10px;")
        self.btn_asignar.clicked.connect(self.procesar_asignacion)
        form_layout.addWidget(self.btn_asignar)
        form_layout.addWidget(QLabel(""))
        self.btn_lanzar_tv = QPushButton("📺 Transmitir Rol a Pantalla Externa")
        self.btn_lanzar_tv.setStyleSheet("background-color: #1A1A1A; color: #C9A227; font-weight: bold; padding: 8px; border: 1px solid #C9A227;")
        self.btn_lanzar_tv.clicked.connect(self.lanzar_pantalla_externa)
        form_layout.addWidget(self.btn_lanzar_tv)
        form_layout.addStretch()
        
        tabla_layout = QVBoxLayout()
        tabla_layout.addWidget(QLabel("### ROL DE GUARDIA ACTIVO (FILA DE ESPERA DEL LABORATORIO) ###"))
        self.tabla_rol = QTableWidget()
        self.tabla_rol.setColumnCount(4)
        self.tabla_rol.setHorizontalHeaderLabels(["Posición", "Perito", "Guardia", "Estado en Base"])
        self.tabla_rol.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_rol.setFixedHeight(150)
        tabla_layout.addWidget(self.tabla_rol)
        tabla_layout.addWidget(QLabel("### MONITOREO EN TIEMPO REAL: PERSONAL EN CAMPO ###"))
        self.tabla_servicios = QTableWidget()
        self.tabla_servicios.setColumnCount(4)
        self.tabla_servicios.setHorizontalHeaderLabels(["Oficio", "Hecho", "Perito Asignado", "Estatus"])
        self.tabla_servicios.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tabla_layout.addWidget(self.tabla_servicios)
        btn_eliminar_servicio = QPushButton("Eliminar Servicio Seleccionado (Error / Declina MP)")
        btn_eliminar_servicio.setStyleSheet("background-color: #555555; color: white; font-weight: bold; padding: 7px;")
        btn_eliminar_servicio.clicked.connect(self.eliminar_servicio_gui)
        tabla_layout.addWidget(btn_eliminar_servicio)
        layout_principal.addLayout(form_layout, stretch=2)
        layout_principal.addLayout(tabla_layout, stretch=3)
        self.tab_asignacion.setLayout(layout_principal)
 
    def lanzar_pantalla_externa(self):
        try: subprocess.Popen(["pythonw", "pantalla_publica.py"])
        except Exception as e: QMessageBox.critical(self, "Error", f"No se pudo iniciar la pantalla externa: {str(e)}")
 
    def crear_pestana_recursos(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel("### REGISTRAR PERITO DE GUARDIA ###"))
        layout_p = QHBoxLayout()
        self.input_p_nombre = QLineEdit()
        self.input_p_nombre.setPlaceholderText("Nombre Completo")
        self.input_p_gafete = QLineEdit()
        self.input_p_gafete.setPlaceholderText("Gafete / Identificador")
        self.input_p_telegram = QLineEdit()
        self.input_p_telegram.setPlaceholderText("ID Telegram Celular (Solo Numeros)")
        self.combo_p_guardia = QComboBox()
        self.combo_p_guardia.addItems(["Guardia A", "Guardia B", "Guardia C", "Guardia D"])
        btn_guardar_perito = QPushButton("Guardar Perito")
        btn_guardar_perito.clicked.connect(self.registrar_perito_gui)
        layout_p.addWidget(self.input_p_nombre)
        layout_p.addWidget(self.input_p_gafete)
        layout_p.addWidget(self.input_p_telegram)
        layout_p.addWidget(self.combo_p_guardia)
        layout_p.addWidget(btn_guardar_perito)
        layout.addLayout(layout_p)
        self.tabla_peritos = QTableWidget()
        self.tabla_peritos.setColumnCount(5)
        self.tabla_peritos.setHorizontalHeaderLabels(["ID", "Nombre Perito", "Gafete", "Guardia", "ID Telegram"])
        self.tabla_peritos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabla_peritos)
        btn_eliminar_perito = QPushButton("Eliminar Perito Seleccionado")
        btn_eliminar_perito.setStyleSheet("background-color: #555555; color: white; font-weight: bold; margin-bottom: 10px;")
        btn_eliminar_perito.clicked.connect(self.eliminar_perito_gui)
        layout.addWidget(btn_eliminar_perito)
        layout.addWidget(QLabel("### REGISTRAR UNIDAD VEHICULAR ###"))
        layout_v = QHBoxLayout()
        self.input_v_placas = QLineEdit()
        self.input_v_placas.setPlaceholderText("Placas")
        self.input_v_modelo = QLineEdit()
        self.input_v_modelo.setPlaceholderText("Marca y Modelo (ej. RAM 4x4)")
        btn_guardar_vehiculo = QPushButton("Guardar Vehiculo")
        btn_guardar_vehiculo.clicked.connect(self.registrar_vehiculo_gui)
        layout_v.addWidget(self.input_v_placas)
        layout_v.addWidget(self.input_v_modelo)
        layout_v.addWidget(btn_guardar_vehiculo)
        layout.addLayout(layout_v)
        self.tabla_vehiculos = QTableWidget()
        self.tabla_vehiculos.setColumnCount(4)
        self.tabla_vehiculos.setHorizontalHeaderLabels(["ID", "Placas", "Modelo", "Estatus"])
        self.tabla_vehiculos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabla_vehiculos)
        btn_eliminar_vehiculo = QPushButton("Eliminar Vehiculo Seleccionado")
        btn_eliminar_vehiculo.setStyleSheet("background-color: #555555; color: white; font-weight: bold;")
        btn_eliminar_vehiculo.clicked.connect(self.eliminar_vehiculo_gui)
        layout.addWidget(btn_eliminar_vehiculo)
        self.tab_recursos.setLayout(layout)
 
    def enviar_alerta_telegram(self, chat_id, oficio, hecho, lugar, municipio, unidad):
        if not chat_id or str(chat_id).strip() == "" or not str(chat_id).strip().isdigit(): return
        keyboard = {"inline_keyboard": [[{"text": "✅ Liberar Servicio", "callback_data": f"liberar_{oficio}"}]]}
        texto_mensaje = (f"🚨 *IJCF - ALERTA DE ASIGNACION* 🚨\n\n*Se te ha despachado un servicio técnico en campo:*\n"
                        f"• *Oficio:* {oficio}\n• *Hecho:* {hecho}\n• *Lugar:* {lugar}, {municipio}\n"
                        f"• *Unidad:* {unidad}\n\n➔ _Por favor, presiona el botón para finalizar._")
        url = f"https://api.telegram.org/bot{TOKEN_TELEGRAM}/sendMessage"
        payload = {"chat_id": chat_id.strip(), "text": texto_mensaje, "parse_mode": "Markdown", "reply_markup": keyboard}
        try: requests.post(url, json=payload, timeout=5)
        except: pass
 
    def actualizar_combos_y_tablas(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        self.combo_peritos.clear()
        cursor.execute("SELECT id_perito, nombre_completo, estatus FROM peritos ORDER BY orden_rol ASC, id_perito ASC")
        peritos_combo = cursor.fetchall()
        for row in peritos_combo:
            tag = " [🟢 Fila]" if row[2] != 'En Campo' else " [🔴 En Campo]"
            self.combo_peritos.addItem(row[1] + tag, row[0])
        cursor.execute("SELECT nombre_completo, guardia, estatus FROM peritos ORDER BY orden_rol ASC, id_perito ASC")
        fila_banco = cursor.fetchall()
        self.tabla_rol.setRowCount(len(fila_banco))
        for i, row in enumerate(fila_banco):
            posicion = "1 (Siguiente)" if i == 0 else f"{i+1}"
            estado_texto = "🟢 Preparado / En Espera" if row[2] != 'En Campo' else "🔴 Atendiendo en Campo"
            self.tabla_rol.setItem(i, 0, QTableWidgetItem(posicion))
            self.tabla_rol.setItem(i, 1, QTableWidgetItem(row[0]))
            self.tabla_rol.setItem(i, 2, QTableWidgetItem(row[1]))
            self.tabla_rol.setItem(i, 3, QTableWidgetItem(estado_texto))
        self.combo_vehiculos.clear()
        cursor.execute("SELECT id_vehiculo, placas, marca_modelo FROM vehiculos WHERE estatus = 'Disponible'")
        for row in cursor.fetchall():
            self.combo_vehiculos.addItem(f"{row[1]} ({row[2]})", row[0])
        cursor.execute("""
            SELECT s.oficio_solicitud, s.hecho_delictuoso, p.nombre_completo, s.estatus_operativo 
            FROM servicios s
            LEFT JOIN peritos p ON s.id_perito_asignado = p.id_perito
            WHERE s.estatus_operativo = 'En Campo'
        """)
        servicios = cursor.fetchall()
        self.tabla_servicios.setRowCount(len(servicios))
        for i, fila in enumerate(servicios):
            for j, valor in enumerate(fila):
                self.tabla_servicios.setItem(i, j, QTableWidgetItem(str(valor)))
        cursor.execute("SELECT id_perito, nombre_completo, gafete, guardia, telegram_id FROM peritos")
        peritos = cursor.fetchall()
        self.tabla_peritos.setRowCount(len(peritos))
        for i, fila in enumerate(peritos):
            for j, valor in enumerate(fila):
                self.tabla_peritos.setItem(i, j, QTableWidgetItem(str(valor)))
        cursor.execute("SELECT id_vehiculo, placas, marca_modelo, estatus FROM vehiculos")
        vehiculos = cursor.fetchall()
        self.tabla_vehiculos.setRowCount(len(vehiculos))
        for i, fila in enumerate(vehiculos):
            for j, valor in enumerate(fila):
                self.tabla_vehiculos.setItem(i, j, QTableWidgetItem(str(valor)))
        conn.close()
 
    def procesar_asignacion(self):
        oficio = self.input_oficio.text().strip()
        ci = self.input_ci.text().strip()
        aut = self.input_autoridad.text().strip()
        hecho = self.input_hecho.text().strip()
        lug = self.input_lugar.text().strip()
        mun = self.input_mun_col.text().strip()
        id_perito = self.combo_peritos.currentData()
        id_vehiculo = self.combo_vehiculos.currentData()
        if not oficio or not hecho or not id_perito or not id_vehiculo:
            QMessageBox.warning(self, "Faltan datos", "Completa los campos obligatorios.")
            return
        fecha = datetime.datetime.now().strftime("%Y-%m-%d")
        hora = datetime.datetime.now().strftime("%H:%M")
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO servicios (oficio_solicitud, carpeta_investigacion, autoridad_solicitante, hecho_delictuoso, lugar_hechos, municipio_colonia, fecha_recepcion, hora_notificacion, estatus_operativo, id_perito_asignado, id_vehiculo_asignado)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'En Campo', ?, ?)
            """, (oficio, ci, aut, hecho, lug, mun, fecha, hora, id_perito, id_vehiculo))
            cursor.execute("UPDATE vehiculos SET estatus = 'En Campo' WHERE id_vehiculo = ?", (id_vehiculo,))
            cursor.execute("SELECT MAX(orden_rol) FROM peritos")
            max_orden = cursor.fetchone()[0] or 0
            cursor.execute("UPDATE peritos SET estatus = 'En Campo', orden_rol = ? WHERE id_perito = ?", (max_orden + 1, id_perito))
            cursor.execute("SELECT telegram_id FROM peritos WHERE id_perito = ?", (id_perito,))
            tel_id = cursor.fetchone()[0]
            cursor.execute("SELECT placas, marca_modelo FROM vehiculos WHERE id_vehiculo = ?", (id_vehiculo,))
            v_info = cursor.fetchone()
            unidad_txt = f"{v_info[1]} [Placas: {v_info[0]}]"
            conn.commit()
            self.enviar_alerta_telegram(tel_id, oficio, hecho, lug, mun, unidad_txt)
            self.input_oficio.clear(); self.input_ci.clear()
            self.input_hecho.clear(); self.input_lugar.clear(); self.input_mun_col.clear()
            QMessageBox.information(self, "Despachado", f"Servicio {oficio} registrado.")
        except sqlite3.IntegrityError: QMessageBox.critical(self, "Error", "El numero de oficio ya existe.")
        finally:
            conn.close()
            self.actualizar_combos_y_tablas()
 
    def eliminar_servicio_gui(self):
        fila_seleccionada = self.tabla_servicios.currentRow()
        if fila_seleccionada < 0: return
        oficio = self.tabla_servicios.item(fila_seleccionada, 0).text()
        if QMessageBox.question(self, "Cancelar", f"¿Eliminar servicio {oficio}?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            res = cursor.execute("SELECT id_vehiculo_asignado, id_perito_asignado FROM servicios WHERE oficio_solicitud = ?", (oficio,)).fetchone()
            if res:
                cursor.execute("UPDATE vehiculos SET estatus = 'Disponible' WHERE id_vehiculo = ?", (res[0],))
                cursor.execute("UPDATE peritos SET estatus = 'Disponible' WHERE id_perito = ?", (res[1],))
                cursor.execute("DELETE FROM servicios WHERE oficio_solicitud = ?", (oficio,))
                conn.commit()
            conn.close()
            self.actualizar_combos_y_tablas()
 
    def registrar_perito_gui(self):
        nombre = self.input_p_nombre.text().strip(); gafete = self.input_p_gafete.text().strip()
        tel_id = self.input_p_telegram.text().strip(); guardia = self.combo_p_guardia.currentText()
        if not nombre or not gafete: return
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO peritos (nombre_completo, gafete, guardia, estatus, orden_rol, telegram_id) VALUES (?, ?, ?, 'Disponible', 0, ?)", (nombre, gafete, guardia, tel_id))
            conn.commit()
            self.input_p_nombre.clear(); self.input_p_gafete.clear(); self.input_p_telegram.clear()
            self.actualizar_combos_y_tablas()
        except sqlite3.IntegrityError: QMessageBox.critical(self, "Error", "Gafete duplicado.")
        finally:
            conn.close()
 
    def eliminar_perito_gui(self):
        fila = self.tabla_peritos.currentRow()
        if fila >= 0:
            id_perito = self.tabla_peritos.item(fila, 0).text()
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM peritos WHERE id_perito = ?", (id_perito,))
            conn.commit(); conn.close()
            self.actualizar_combos_y_tablas()
 
    def registrar_vehiculo_gui(self):
        placas = self.input_v_placas.text().strip(); modelo = self.input_v_modelo.text().strip()
        if not placas or not modelo: return
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO vehiculos (placas, marca_modelo) VALUES (?, ?)", (placas, modelo))
        conn.commit(); conn.close()
        self.input_v_placas.clear(); self.input_v_modelo.clear()
        self.actualizar_combos_y_tablas()
 
    def eliminar_vehiculo_gui(self):
        fila = self.tabla_vehiculos.currentRow()
        if fila >= 0:
            id_vehiculo = self.tabla_vehiculos.item(fila, 0).text()
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM vehiculos WHERE id_vehiculo = ?", (id_vehiculo,))
            conn.commit(); conn.close()
            self.actualizar_combos_y_tablas()
 
if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = VentanaBaseLaboratorio()
    ventana.show()
    sys.exit(app.exec())