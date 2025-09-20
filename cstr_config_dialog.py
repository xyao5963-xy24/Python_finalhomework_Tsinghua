from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QDoubleSpinBox, QMessageBox, QGroupBox, QFormLayout, QComboBox
)
from PyQt6.QtCore import Qt
from services.simulation import SimulationService

class CSTRConfigDialog(QDialog):
    def __init__(self, reactions_meta: list[dict], component_records: list[dict] | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("配置全混釜（CSTR）动态模拟")
        self._rx_meta = reactions_meta or []
        self._sim = SimulationService()
        self.sim_result: dict | None = None  # {'time': [...], 'series': {name:[...], ...}, 'temperature': [...]}
        # 物性映射（只需 Cp，用于能量方程；浓度由用户直接输入）
        self._cp_map: dict[str, float] = {}
        for rec in (component_records or []):
            name = (rec.get("name") or "").strip()
            if not name:
                continue
            self._cp_map[name] = float(rec.get("cp_input", 75.0))
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("仅允许选择一个基元反应；为涉及该反应的物种输入进料浓度，统一的进料体积流率与温度；设置反应器与换热夹套参数。"))

        # 反应选择（单选）
        group_rx = QGroupBox("可选反应")
        group_rx_layout = QHBoxLayout(group_rx)
        self.lst_rx = QListWidget()
        self.lst_rx.setSelectionMode(self.lst_rx.SelectionMode.SingleSelection)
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
        self.btn_clear_sel = QPushButton("清除选择")
        self.btn_load = QPushButton("加载物种列表")
        btns_side.addWidget(self.btn_clear_sel)
        btns_side.addStretch(1)
        btns_side.addWidget(self.btn_load)
        group_rx_layout.addLayout(btns_side)
        layout.addWidget(group_rx)

        # 进料参数：物种进料浓度表 + 统一 F_in/T_in
        group_feed = QGroupBox("进料参数")
        feed_layout = QVBoxLayout(group_feed)
        self.feed_table = QTableWidget(0, 2, self)
        self.feed_table.setHorizontalHeaderLabels(["物种", "进料浓度 C_in (mol/m^3)"])
        self.feed_table.horizontalHeader().setStretchLastSection(True)
        feed_layout.addWidget(self.feed_table)

        form_feed = QFormLayout()
        self.spin_Fin = QDoubleSpinBox()
        self.spin_Fin.setRange(0.0, 1e6)
        self.spin_Fin.setDecimals(6)
        self.spin_Fin.setSingleStep(0.001)
        self.spin_Fin.setValue(0.1)  # m^3/s
        form_feed.addRow("进料体积流率 F_in (m^3/s):", self.spin_Fin)

        self.spin_Tin = QDoubleSpinBox()
        self.spin_Tin.setRange(1.0, 5000.0)
        self.spin_Tin.setDecimals(2)
        self.spin_Tin.setSingleStep(1.0)
        self.spin_Tin.setValue(320.0)
        form_feed.addRow("进料温度 T_in (K):", self.spin_Tin)
        feed_layout.addLayout(form_feed)
        layout.addWidget(group_feed)

        # 反应器与夹套参数
        group_rxr = QGroupBox("反应器与夹套参数")
        form_rxr = QFormLayout(group_rxr)

        self.spin_V = QDoubleSpinBox()
        self.spin_V.setRange(1e-9, 1e6)
        self.spin_V.setDecimals(6)
        self.spin_V.setSingleStep(0.001)
        self.spin_V.setValue(5.0)  # m^3
        form_rxr.addRow("反应器体积 V (m^3):", self.spin_V)

        self.spin_U = QDoubleSpinBox()
        self.spin_U.setRange(0.0, 1e6)
        self.spin_U.setDecimals(2)
        self.spin_U.setSingleStep(10.0)
        self.spin_U.setValue(1000.0)  # W/m^2/K
        form_rxr.addRow("总传热系数 U (W/m^2/K):", self.spin_U)

        self.spin_A = QDoubleSpinBox()
        self.spin_A.setRange(0.0, 1e6)
        self.spin_A.setDecimals(3)
        self.spin_A.setSingleStep(0.1)
        self.spin_A.setValue(20.0)  # m^2
        form_rxr.addRow("换热面积 A (m^2):", self.spin_A)

        self.spin_Tc_in = QDoubleSpinBox()
        self.spin_Tc_in.setRange(1.0, 5000.0)
        self.spin_Tc_in.setDecimals(2)
        self.spin_Tc_in.setSingleStep(1.0)
        self.spin_Tc_in.setValue(298.15)
        form_rxr.addRow("冷却介质入口温度 T_c,in (K):", self.spin_Tc_in)

        self.spin_mdot_c = QDoubleSpinBox()
        self.spin_mdot_c.setRange(0.0, 1e9)
        self.spin_mdot_c.setDecimals(3)
        self.spin_mdot_c.setSingleStep(0.1)
        self.spin_mdot_c.setValue(10.0)  # kg/s
        form_rxr.addRow("冷却介质量流量 m_c (kg/s):", self.spin_mdot_c)

        self.spin_cp_c = QDoubleSpinBox()
        self.spin_cp_c.setRange(0.0, 1e8)
        self.spin_cp_c.setDecimals(1)
        self.spin_cp_c.setSingleStep(10.0)
        self.spin_cp_c.setValue(4180.0)  # J/kg/K
        form_rxr.addRow("冷却介质比热容 c_p,c (J/kg/K):", self.spin_cp_c)

        self.spin_tspan = QDoubleSpinBox()
        self.spin_tspan.setRange(1.0, 1e6)
        self.spin_tspan.setDecimals(1)
        self.spin_tspan.setSingleStep(1.0)
        self.spin_tspan.setValue(100.0)  # s
        form_rxr.addRow("模拟时间长度 (s):", self.spin_tspan)

        layout.addWidget(group_rxr)

        # ODE 求解器选择
        solver_row = QHBoxLayout()
        solver_row.addWidget(QLabel("ODE 求解器："))
        self.cmb_solver = QComboBox(self)
        self.cmb_solver.addItems(["RK45 (自适应)", "RK2 (显式二阶)", "IRK (隐式四阶)"])
        self.cmb_solver.setCurrentIndex(0)
        solver_row.addWidget(self.cmb_solver)
        solver_row.addStretch(1)
        layout.addLayout(solver_row)

        # 底部按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)
        self.btn_start = QPushButton("开始模拟")
        self.btn_cancel = QPushButton("取消")
        btn_layout.addWidget(self.btn_start)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)

        # 连接信号
        self.btn_clear_sel.clicked.connect(self._on_clear_select)
        self.btn_load.clicked.connect(self._on_load_species)
        self.btn_start.clicked.connect(self._on_start)
        self.btn_cancel.clicked.connect(self.reject)

    def _checked_reaction(self) -> dict | None:
        selected = []
        for i in range(self.lst_rx.count()):
            it = self.lst_rx.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                meta = it.data(Qt.ItemDataRole.UserRole) or {}
                if isinstance(meta.get("nu_r"), dict) and isinstance(meta.get("nu_p"), dict):
                    selected.append(meta)
                else:
                    QMessageBox.warning(self, "数据不完整", f"反应缺少计量数：{it.text()}")
                    return None
        if len(selected) == 0:
            QMessageBox.warning(self, "请选择反应", "请先选择一个反应。")
            return None
        if len(selected) > 1:
            QMessageBox.warning(self, "仅允许一个反应", "CSTR 仅允许发生一个反应，请只选择一个。")
            return None
        return selected[0]

    def _on_clear_select(self):
        for i in range(self.lst_rx.count()):
            self.lst_rx.item(i).setCheckState(Qt.CheckState.Unchecked)
        self.feed_table.setRowCount(0)

    def _on_load_species(self):
        meta = self._checked_reaction()
        if not meta:
            return
        species = sorted(set((meta.get("nu_r") or {}).keys()) | set((meta.get("nu_p") or {}).keys()))
        self.feed_table.setRowCount(0)
        for idx, s in enumerate(species):
            r = self.feed_table.rowCount()
            self.feed_table.insertRow(r)
            name_item = QTableWidgetItem(s)
            name_item.setData(Qt.ItemDataRole.UserRole, {"species": s})
            self.feed_table.setItem(r, 0, name_item)

            spin_Cin = QDoubleSpinBox()
            spin_Cin.setRange(0.0, 1e12)
            spin_Cin.setDecimals(6)
            spin_Cin.setSingleStep(0.001)
            spin_Cin.setValue(10.0 if idx == 0 else 1.0)
            spin_Cin.setToolTip("进料浓度 (mol/m^3)")
            self.feed_table.setCellWidget(r, 1, spin_Cin)

    def _collect_feed(self) -> tuple[dict, float, float]:
        Cin_map: dict[str, float] = {}
        for r in range(self.feed_table.rowCount()):
            name_item = self.feed_table.item(r, 0)
            if not name_item:
                continue
            meta = name_item.data(Qt.ItemDataRole.UserRole) or {}
            sp = (meta.get("species") or "").strip()
            if not sp:
                continue
            w = self.feed_table.cellWidget(r, 1)
            val = float(w.value()) if isinstance(w, QDoubleSpinBox) else 0.0
            Cin_map[sp] = max(0.0, val)
        F_in = float(self.spin_Fin.value())
        T_in = float(self.spin_Tin.value())
        return Cin_map, F_in, T_in

    def _collect_reactor_params(self) -> dict:
        return {
            "V": float(self.spin_V.value()),
            "U": float(self.spin_U.value()),
            "A": float(self.spin_A.value()),
            "T_c_in": float(self.spin_Tc_in.value()),
            "m_dot_c": float(self.spin_mdot_c.value()),
            "cp_c": float(self.spin_cp_c.value())
        }

    def _on_start(self):
        meta = self._checked_reaction()
        if not meta:
            return
        Cin_map, F_in, T_in = self._collect_feed()
        if F_in <= 0.0:
            QMessageBox.warning(self, "进料体积流率", "F_in 必须为正。")
            return
        if not any(v > 0 for v in Cin_map.values()):
            QMessageBox.warning(self, "进料浓度", "请至少为一个物种输入正的进料浓度。")
            return
        rxr_params = self._collect_reactor_params()
        solver_text = self.cmb_solver.currentText()
        solver_map = {
            "RK45 (自适应)": "RK45",
            "RK2 (显式二阶)": "RK2",
            "IRK (隐式四阶)": "IRK",
        }
        solver = solver_map.get(solver_text, "RK45")

        try:
            result = self._sim.run_cstr_simulation(
                feed_conc=Cin_map,
                reaction=meta,
                cp_map=self._cp_map,
                F_in=F_in,
                T_in=T_in,
                reactor=rxr_params,
                total_time=self.spin_tspan.value(),
                steps=50000,
                solver=solver
            )
        except Exception as e:
            QMessageBox.critical(self, "Simulation Error", str(e))
            return

        # 将输入一并返回，主窗口将据此自动更新示意画布
        result["inputs"] = {
            "feed_conc": Cin_map,
            "T_in": T_in,
            "reactor": rxr_params
        }
        self.sim_result = result
        self.accept()