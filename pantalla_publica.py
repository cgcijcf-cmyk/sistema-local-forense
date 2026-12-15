import sys
import sqlite3
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem, 
                             QHeaderView)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QFont, QColor

DB_NAME = "criminalistica_campo.db"

class PantallaPublicaRol(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IJCF - Tablero Informativo Laboratorio de Criminalística de Campo")
        self.resize(1000, 700)
        
        self.setStyleSheet("""
            QMainWindow { background-color: #1A1A1A; }
            QLabel { color: #FFFFFF; font-weight: bold; }
            QTableWidget { 
                background-color: #262626; 
                color: #FFFFFF; 
                gridline-color: #404040; 
                border: none;
                font-size: 16px;
            }
            QHeaderView::section { 
                background-color: #333333; 
                color: #DCDCDC; 
                padding: 8px; 
                font-size: 14px; 
                font-weight: bold;
                border: 1px solid #404040;
            }
        """)
        
        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        layout = QVBoxLayout(widget_central)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)
        
        self.lbl_titulo = QLabel("INSTITUTO JALISCIENSE DE CIENCIAS FORENSES")
        self.lbl_titulo.setFont(QFont("Arial", 22))
        self.lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_titulo.setStyleSheet("color: #C9A227;")
        layout.addWidget(self.lbl_titulo)
        
        layout.addWidget(QLabel("➔ ROL DE GUARDIA ACTIVO (FILA DE ESPERA)"))
        self.tabla_rol = QTableWidget()
        self.tabla_rol.setColumnCount(4)
        self.tabla_rol.setHorizontalHeaderLabels(["Turno", "Perito Forense", "Guardia", "Estado Actual"])
        self.tabla_rol.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_rol.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        
        # CORRECCIÓN AQUÍ: Se ajustó al formato correcto de PyQt6 para evitar el AttributeError
        self.tabla_rol.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.tabla_rol, stretch=2)
        
        layout.addWidget(QLabel("➔ PERSONAL DESPACHADO EN CAMPO (MONITOREO EN VIVO)"))
        self.tabla_servicios = QTableWidget()
        self.tabla_servicios.setColumnCount(4)
        self.tabla_servicios.setHorizontalHeaderLabels(["Oficio Solicitud", "Hecho Delictuoso", "Perito Asignado", "Estatus Operativo"])
        self.tabla_servicios.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_servicios.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabla_servicios.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.tabla_servicios, stretch=3)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.actualizar_tablero)
        self.timer.start(3000)
        
        self.actualizar_tablero()

    def actualizar_tablero(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute("SELECT nombre_completo, guardia, estatus FROM peritos ORDER BY orden_rol ASC, id_perito ASC")
        fila_banco = cursor.fetchall()
        self.tabla_rol.setRowCount(len(fila_banco))
        for i, row in enumerate(fila_banco):
            posicion = "1° (Siguiente en Salir)" if i == 0 else f"{i+1}°"
            estado_texto = "🟢 DISPONIBLE / EN BASE" if row[2] != 'En Campo' else "🔴 ATENDIENDO EN CAMPO"
            
            item_pos = QTableWidgetItem(posicion)
            item_nom = QTableWidgetItem(row[0])
            item_gua = QTableWidgetItem(row[1])
            item_est = QTableWidgetItem(estado_texto)
            
            if row[2] == 'En Campo':
                item_est.setForeground(QColor("#FF6B6B"))
            else:
                if i == 0:
                    item_est.setForeground(QColor("#51CF66"))
                    item_pos.setFont(QFont("Arial", 16, QFont.Weight.Bold))
                    item_nom.setFont(QFont("Arial", 16, QFont.Weight.Bold))
                else:
                    item_est.setForeground(QColor("#A0A0A0"))
            
            self.tabla_rol.setItem(i, 0, item_pos)
            self.tabla_rol.setItem(i, 1, item_nom)
            self.tabla_rol.setItem(i, 2, item_gua)
            self.tabla_rol.setItem(i, 3, item_est)
            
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
                item = QTableWidgetItem(str(valor))
                if j == 3:
                    item.setForeground(QColor("#FFD43B"))
                self.tabla_servicios.setItem(i, j, item)
                
        conn.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = PantallaPublicaRol()
    ventana.show()
    sys.exit(app.exec())