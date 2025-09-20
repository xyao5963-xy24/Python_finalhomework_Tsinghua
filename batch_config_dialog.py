from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QDoubleSpinBox, QMessageBox, QGroupBox, QComboBox
)
from PyQt6.QtCore import Qt
from services.simulation import SimulationService

class BatchConfigDialog(QDialog):
    def __init__(self, reactions_meta: list[dict], component_records: list[dict] | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("配置间歇釜反应器模拟案例")
        self._rx_meta = reactions_meta or []
        self._sim = SimulationService()
        self.sim_result: dict | None = None  # {'time': [...], 'series': {name:[...], ...}}
        self._cp_map: dict[str, float] = {}
        self._mw_map: dict[str, float] = {}   
        self._rho_map: dict[str, float] = {} 
        for rec in (component_records or []):
            name = (rec.get("name") or "").strip()
            if not name:
                continue
            self._cp_map[name] = float(rec.get("cp_input", 75.0))
            self._mw_map[name] = float(rec.get("mw_input", 18.015))
            self._rho_map[name] = float(rec.get("density_input", 990.0))
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("选择间歇釜中发生的所有基元反应, 并输入各反应物的投料量和温度。"))

        group_rx = QGroupBox("可选反应")
        group_rx_layout = QHBoxLayout(group_rx)
        self.lst_rx = QListWidget()
        for meta in self._rx_meta:
            name = meta.get("name") or "(Unnamed)"
            rx = meta.get("reaction") or ""
            item = QListWidgetItem(f"[{name}] {rx}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, meta)
            self.lst_rx.addItem(item)
        group_rx_layout.addWidget(self.lst_rx, 1)
        btns_side = QVBoxLayout()
        self.btn_sel_all = QPushButton("全选")
        self.btn_clear = QPushButton("清楚")
        self.btn_load = QPushButton("开始配置投料参数")
        btns_side.addWidget(self.btn_sel_all)
        btns_side.addWidget(self.btn_clear)
        btns_side.addStretch(1)
        btns_side.addWidget(self.btn_load)
        group_rx_layout.addLayout(btns_side)

        layout.addWidget(group_rx)

        group_feed = QGroupBox("投料参数")
        feed_layout = QVBoxLayout(group_feed)
        self.feed_table = QTableWidget(0, 3, self)
        # 原为 “投料量 (kg 或 m^3)”，统一为质量(kg)
        self.feed_table.setHorizontalHeaderLabels(["投料物种", "投料量 (kg)", "温度 (K)"])
        self.feed_table.horizontalHeader().setStretchLastSection(True)
        feed_layout.addWidget(self.feed_table)

        layout.addWidget(group_feed)

        # ODE 求解器选择
        solver_row = QHBoxLayout()
        solver_row.addWidget(QLabel("ODE 求解器："))
        self.cmb_solver = QComboBox(self)
        self.cmb_solver.addItems(["RK45 (自适应)", "RK2 (显式二阶)", "IRK (隐式四阶)"])
        self.cmb_solver.setCurrentIndex(0)
        solver_row.addWidget(self.cmb_solver)
        solver_row.addStretch(1)
        layout.addLayout(solver_row)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)
        self.btn_start = QPushButton("开始模拟")
        self.btn_cancel = QPushButton("取消")
        btn_layout.addWidget(self.btn_start)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

        self.btn_sel_all.clicked.connect(self._on_select_all)
        self.btn_clear.clicked.connect(self._on_clear)
        self.btn_load.clicked.connect(self._on_load_reactants)
        self.btn_start.clicked.connect(self._on_start)
        self.btn_cancel.clicked.connect(self.reject)

    def _checked_reactions(self) -> list[dict]:
        checked_reactions_lst = []
        for i in range(self.lst_rx.count()):
            it = self.lst_rx.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                meta = it.data(Qt.ItemDataRole.UserRole) or {}
                if (isinstance(meta.get("nu_r"), dict) and isinstance(meta.get("nu_p"), dict)):
                    checked_reactions_lst.append(meta)
                else:
                    QMessageBox.warning(self, "Reaction Data Missing", f"Reaction data missing for: {it.text()}")
        return checked_reactions_lst

    def _on_select_all(self):
        for i in range(self.lst_rx.count()):
            self.lst_rx.item(i).setCheckState(Qt.CheckState.Checked)

    def _on_clear(self):
        for i in range(self.lst_rx.count()):
            self.lst_rx.item(i).setCheckState(Qt.CheckState.Unchecked)
        self.feed_table.setRowCount(0)

    def _on_load_reactants(self):
        selected = self._checked_reactions()
        if not selected:
            QMessageBox.warning(self, "Reactions", "Please select at least one reaction.")
            return

        # 列出“组件库”中的所有物种，未填写质量默认为0
        all_species = sorted(set(self._mw_map.keys()) | set(self._rho_map.keys()) | set(self._cp_map.keys()))

        self.feed_table.setRowCount(0)
        for idx, s in enumerate(all_species):
            r = self.feed_table.rowCount()
            self.feed_table.insertRow(r)
            name_item = QTableWidgetItem(s)
            name_item.setData(Qt.ItemDataRole.UserRole, {"species": s})
            self.feed_table.setItem(r, 0, name_item)

            spin_mass = QDoubleSpinBox()
            spin_mass.setRange(0.0, 1e12)
            spin_mass.setDecimals(2)
            spin_mass.setSingleStep(0.01)
            spin_mass.setValue(1.0 if idx == 0 else 0.0)  # 第一项给1kg示例，其余为0
            spin_mass.setToolTip("投料质量 (kg)")
            self.feed_table.setCellWidget(r, 1, spin_mass)

            spin_T = QDoubleSpinBox()
            spin_T.setRange(1.0, 5000.0)
            spin_T.setDecimals(2)
            spin_T.setSingleStep(1.0)
            spin_T.setValue(298.15)
            spin_T.setToolTip("投料温度 (K)")
            self.feed_table.setCellWidget(r, 2, spin_T)

    def _collect_feed(self) -> tuple[dict, dict]:
        """返回 (mass_all: {species: kg}, T_all: {species: K})，未填写的质量为0。"""
        mass_all: dict[str, float] = {}
        T_all: dict[str, float] = {}
        for r in range(self.feed_table.rowCount()):
            name_item = self.feed_table.item(r, 0)
            if not name_item:
                continue
            meta = name_item.data(Qt.ItemDataRole.UserRole) or {}
            sp = (meta.get("species") or "").strip()
            if not sp:
                continue
            qty_w = self.feed_table.cellWidget(r, 1)
            Tw = self.feed_table.cellWidget(r, 2)
            qty = float(qty_w.value()) if isinstance(qty_w, QDoubleSpinBox) else 0.0
            T = float(Tw.value()) if isinstance(Tw, QDoubleSpinBox) else 298.15
            mass_all[sp] = max(0.0, qty)
            T_all[sp] = T
        return mass_all, T_all

    def _on_start(self):
        selected = self._checked_reactions()
        if not selected:
            QMessageBox.warning(self, "Reactions", "Please select at least one reaction.")
            return
        mass_all, T_all = self._collect_feed()
        if not any(v > 0 for v in mass_all.values()):
            QMessageBox.warning(self, "Feed", "Please input at least one positive mass.")
            return

        # 解析用户选择的求解器
        solver_text = self.cmb_solver.currentText()
        solver_map = {
            "RK45 (自适应)": "RK45",
            "RK2 (显式二阶)": "RK2",
            "IRK (隐式四阶)": "IRK",
        }
        solver = solver_map.get(solver_text, "RK45")

        try:
            result = self._sim.run_batch_simulation(
                mass_all, selected,
                cp_map=self._cp_map, mw_map=self._mw_map, rho_map=self._rho_map,
                T_feed=T_all, total_time=10.0, steps=99999, solver=solver
            )
        except Exception as e:
            QMessageBox.critical(self, "Simulation Error", str(e))
            return

        t = result.get("time") or []
        concs = result.get("concentrations") or {}
        temp = result.get("temperature") or []
        if not t or not concs:
            QMessageBox.warning(self, "No Data", "No concentration series generated.")
            return

        self.sim_result = {"time": t, "series": concs, "temperature": temp}

        self.accept()