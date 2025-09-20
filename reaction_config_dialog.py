from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QTableWidget, QComboBox, QSpinBox, QPushButton, QMessageBox, QLineEdit, QDoubleSpinBox, 
)

class ReactionConfigDialog(QDialog):
    def __init__(self, components: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("配置基元反应")
        self._components = components or []
        self.reaction_str: str = ""
        self.ref_species = None
        self.reaction_name = ""
        self.k_value: float = 0.1             
        self.Ea_value: float = 100.0           
        self.dH_value: float = -100.0           
        self.nu_r: dict[str, int] = {}
        self.nu_p: dict[str, int] = {}
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.name_edit_line = QLineEdit(self)
        self.name_edit_line.setText(self.reaction_name)
        self.spinbox_k = QDoubleSpinBox(self)
        self.spinbox_k.setRange(0.0, 1e6)
        self.spinbox_k.setDecimals(6)
        self.spinbox_k.setSingleStep(0.01)
        self.spinbox_k.setValue(self.k_value)
        self.spinbox_Ea = QDoubleSpinBox(self)
        self.spinbox_dH = QDoubleSpinBox(self)
        for spinbox in (self.spinbox_Ea, self.spinbox_dH):
            spinbox.setRange(-1e6, 1e6)
            spinbox.setDecimals(2)
            spinbox.setSingleStep(1.0)
            spinbox.setValue(self.Ea_value if spinbox is self.spinbox_Ea else self.dH_value)
        form.addRow("反应名称", self.name_edit_line)
        form.addRow("反应速率常数 k @ 298.15 K:", self.spinbox_k) 
        form.addRow("活化能 Ea (kJ/mol):", self.spinbox_Ea)
        form.addRow("反应热 ΔH (kJ/mol):", self.spinbox_dH)
        layout.addLayout(form)

        self.stoichiometry_table = QTableWidget(3, 3, self)
        self.stoichiometry_table.setHorizontalHeaderLabels(["Role", "Species", "Coef"])
        self.stoichiometry_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.stoichiometry_table)

        for r in range(self.stoichiometry_table.rowCount()):
            self._init_row(r)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("增加反应组分")
        self.btn_del = QPushButton("删除反应组分")
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        btn_layout.addStretch(1)
        self.btn_ok = QPushButton("确定")
        self.btn_cancel = QPushButton("取消")
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)

        self.btn_add.clicked.connect(self._add_row)
        self.btn_del.clicked.connect(self._del_row)
        self.btn_ok.clicked.connect(self._on_ok)
        self.btn_cancel.clicked.connect(self.reject)

    def _init_row(self, r: int):
        """
        在表格的第r行初始化输入是否是反应物/生成物、组分选择、化学计量数控件
        """
        role = QComboBox()
        role.addItems(["反应物", "生成物"])
        self.stoichiometry_table.setCellWidget(r, 0, role)
        spec = QComboBox()
        spec.setEditable(True)
        spec.addItems(self._components)
        self.stoichiometry_table.setCellWidget(r, 1, spec)
        coef = QSpinBox()
        coef.setRange(1, 999)
        coef.setValue(1)
        self.stoichiometry_table.setCellWidget(r, 2, coef)

    def _add_row(self):
        r = self.stoichiometry_table.rowCount()
        self.stoichiometry_table.insertRow(r)
        self._init_row(r)

    def _del_row(self):
        r = self.stoichiometry_table.currentRow()
        if r >= 0:
            self.stoichiometry_table.removeRow(r)

    def _on_ok(self):
        reactants = {}
        products = {}
        reactant_order = []

        for r in range(self.stoichiometry_table.rowCount()):
            role: QComboBox = self.stoichiometry_table.cellWidget(r, 0)
            spec: QComboBox = self.stoichiometry_table.cellWidget(r, 1)
            coef: QSpinBox = self.stoichiometry_table.cellWidget(r, 2)
            if not (role and spec and coef):
                continue
            role_txt = role.currentText().strip()
            name = spec.currentText().strip()
            stoichiometry = int(coef.value())
            if not name:
                continue
            if role_txt == '反应物':
                reactants[name] = reactants.get(name, 0) + stoichiometry
                if name not in reactant_order:
                    reactant_order.append(name)
            elif role_txt == '生成物':
                products[name] = products.get(name, 0) + stoichiometry

        if not reactants or not products:
            QMessageBox.warning(self, "Invalid Reaction", "At least one reactant and one product are required.")
            return

        name = (self.name_edit_line.text() or "").strip()
        if not name:
            QMessageBox.warning(self, "Reaction Name", "Please enter a reaction name.")
            return

        def side_to_str(d: dict[str, int]) -> str:
            parts = []
            for n, c in d.items():
                parts.append(f"{c}{n}" if c != 1 else n)
            return " + ".join(parts)

        left = side_to_str(reactants)
        right = side_to_str(products)
        self.reaction_str = f"{left} -> {right}"
        self.ref_species = reactant_order[0] if reactant_order else next(iter(reactants.keys()))
        self.reaction_name = name
        self.k_value = float(self.spinbox_k.value())      
        self.Ea_value = float(self.spinbox_Ea.value())    
        self.dH_value = float(self.spinbox_dH.value())    
        self.nu_r = reactants.copy()
        self.nu_p = products.copy()

        self.accept()