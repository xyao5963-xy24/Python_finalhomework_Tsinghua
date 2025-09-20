from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QPushButton, QHBoxLayout, QMessageBox
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QDoubleSpinBox  # 新增
from PyQt6.QtWidgets import QHeaderView      # 新增

COMPONENT_PROPERTY = ("mw_input", "density_input", "cp_input")

class ComponentsPage(QWidget):
    """
    组分配置对话框页面内容
    """
    components_lst = pyqtSignal(list)  # emit list[str] of component names

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(900)
        self._build_ui()

    def _build_ui(self):
        """
        页面核心控件布局
        """
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("在这里输入模拟用到的组分信息，例如 H2O, CO2 等等。"))

        self.component_table = QTableWidget(5, 4, self)
        self.component_table.setHorizontalHeaderLabels([
            "组分名称", "分子质量 mw (g/mol)", "密度 rho (kg/m^3)", "定压摩尔热容 Cp (J/mol·K)"
        ])
        header = self.component_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(True)
        layout.addWidget(self.component_table)

        for r in range(self.component_table.rowCount()):
            self._init_row(r)

        btns = QHBoxLayout()
        self.btn_add = QPushButton("Add Row")
        self.btn_del = QPushButton("Remove Row")
        self.btn_add.clicked.connect(self._add_row)
        self.btn_del.clicked.connect(self._remove_row)
        btns.addWidget(self.btn_add)
        btns.addWidget(self.btn_del)
        btns.addStretch(1)
        layout.addLayout(btns)

    def _init_row(self, r: int):
        """
        在表格的第r行初始化输入控件
        """
        if not self.component_table.item(r, 0):
            self.component_table.setItem(r, 0, QTableWidgetItem(""))

        def init_spinbox(range=1e6, decimals=2, step=1.0, value=0.0):
            sb = QDoubleSpinBox()
            sb.setRange(0.0, range)
            sb.setDecimals(decimals)
            sb.setSingleStep(step)
            sb.setValue(value)
            return sb
        
        for col in range(1, 4):
            if not isinstance(self.component_table.cellWidget(r, col), QDoubleSpinBox):
                self.component_table.setCellWidget(r, col, init_spinbox())

    def _add_row(self):
        current_row_count = self.component_table.rowCount()
        self.component_table.insertRow(current_row_count)
        self._init_row(current_row_count)

    def _remove_row(self):
        r = self.component_table.currentRow()
        if r >= 0:
            self.component_table.removeRow(r)

    def get_component_records(self) -> list[dict]:
        """
        获取当前表格中的所有组分记录
        """
        records = []
        existing_record = set()
        for r in range(self.component_table.rowCount()):
            item = self.component_table.item(r, 0)
            name = (item.text() if item else "").strip()
            if not name or name in existing_record:
                continue
            current_record = {"name": name}
            current_record.update({prop: self._get_spinbox_value(r, idx+1) for idx, prop in enumerate(COMPONENT_PROPERTY)})
            records.append(current_record)
            existing_record.add(name)
        self.components_lst.emit([rec["name"] for rec in records])
        return records

    def _get_spinbox_value(self, row: int, col: int) -> float:
        """
        获取表格中指定单元格的浮点数值
        """
        w = self.component_table.cellWidget(row, col)
        if isinstance(w, QDoubleSpinBox):
            return float(w.value())
        else:
            item = self.component_table.item(row, col)
            try:
                return float((item.text() if item else "0").strip())
            except Exception:
                QMessageBox.warning(self, "Invalid quantity", f"Invalid quantity at row {row+1}, column {col+1}. Reset to 0.0.")
                return 0.0

    def set_components(self, records: list[dict]):
        """
        用给定的组分记录列表填充表格
        """
        rows_needed = max(5, len(records))
        while self.component_table.rowCount() < rows_needed:
            self._add_row()
        for r, rec in enumerate(records):
            self.component_table.setItem(r, 0, QTableWidgetItem(str(rec.get("name", ""))))
            if not isinstance(self.component_table.cellWidget(r, 1), QDoubleSpinBox):
                self._init_row(r)
            for col in range(1, 4):
                val = rec.get(COMPONENT_PROPERTY[col-1], 0.0)
                current_widget = self.component_table.cellWidget(r, col)
                if isinstance(current_widget, QDoubleSpinBox):
                    try:
                        current_widget.setValue(float(val))
                    except Exception:
                        current_widget.setValue(0.0)
                else:
                    QMessageBox.warning(self, "Invalid quantity", f"Invalid quantity at row {r+1}, column {col+1}.")