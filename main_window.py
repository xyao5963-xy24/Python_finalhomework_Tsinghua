from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QMessageBox, QHeaderView, QFormLayout, QComboBox,
    QTableWidgetItem, QGroupBox, QDialog, QToolBar,
    QDialogButtonBox, QDoubleSpinBox, QTableWidget, QAbstractItemView
)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt
from views.widgets.reactor_canvas import ReactorCanvas
from views.components_page import ComponentsPage
from views.reaction_config_dialog import ReactionConfigDialog
from views.widgets.mpl_canvas import MatplotlibCanvas
from views.batch_config_dialog import BatchConfigDialog
from views.cstr_config_dialog import CSTRConfigDialog  # 新增导入

DEFAULT_COMPONENTS = [
        {"name": "A", "mw_input": 18.015, "density_input": 997.0, "cp_input": 75.3},
        {"name": "B", "mw_input": 39.997, "density_input": 1320.0, "cp_input": 88.0},
        {"name": "C", "mw_input": 44.01, "density_input": 1.977, "cp_input": 37.1},
        {"name": "D", "mw_input": 16.04, "density_input": 0.717, "cp_input": 35.7},
    ]    # 预置了一些组分数据，供大家参考

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("极简版化工反应器模拟器")
        self.setGeometry(100, 100, 1440, 1080)
         
        self._component_records: list[dict] = []
        self._ref_species_fallback = "A"
        self._build_shell()

    def _build_shell(self):
        # 顶部工具栏
        toolbar = QToolBar("工具栏", self)
        self.addToolBar(toolbar)

        action_components = QAction("配置组分", self)
        action_components.triggered.connect(self._open_components_dialog)
        toolbar.addAction(action_components)

        action_add_rx = QAction("配置新反应", self)
        action_add_rx.triggered.connect(self._on_add_reaction)
        toolbar.addAction(action_add_rx)

        action_batch = QAction("模拟间歇釜", self)
        action_batch.triggered.connect(self._on_configure_batch)
        toolbar.addAction(action_batch)

        action_cstr = QAction("模拟全混釜", self)
        action_cstr.triggered.connect(self._on_configure_cstr)  
        toolbar.addAction(action_cstr)

        # 中心界面：展示已配置信息
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.central_layout = QVBoxLayout(self.central_widget)

        top_bar = QHBoxLayout()
        self.label_components = QLabel("已配置组分: 尚未配置")
        top_bar.addWidget(self.label_components, 1)
        self.central_layout.addLayout(top_bar)

        group_reactions = QGroupBox("已配置反应")
        group_reactions_layout = QHBoxLayout(group_reactions)
        self.reaction_table = QTableWidget(0, 5, self)
        self.reaction_table.setHorizontalHeaderLabels(
            ["基元反应名称", "基元反应方程式", "反应热 ΔH (kJ/mol)", "反应速率常数 k(@298.15 K)", "活化能 Ea (kJ/mol)"]
        )
        self.reaction_table.horizontalHeader().setStretchLastSection(True)
        header = self.reaction_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.reaction_table.verticalHeader().setVisible(False)
        self.reaction_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.reaction_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        group_reactions_layout.addWidget(self.reaction_table, 1)
        vbtns = QVBoxLayout()
        self.btn_add_reaction = QPushButton("增加基元反应")
        self.btn_mod_reaction = QPushButton("修改选中反应")
        self.btn_del_reaction = QPushButton("删除基元反应")
        self.btn_add_reaction.clicked.connect(self._on_add_reaction)
        self.btn_mod_reaction.clicked.connect(self._on_modify_reaction) 
        self.btn_del_reaction.clicked.connect(self._on_delete_selected)
        vbtns.addStretch(1)
        vbtns.addWidget(self.btn_add_reaction)
        vbtns.addWidget(self.btn_mod_reaction)
        vbtns.addWidget(self.btn_del_reaction)
        group_reactions_layout.addLayout(vbtns)

        self.central_layout.addWidget(group_reactions)

        # 顶部：两幅模拟曲线并排
        sim_area = QVBoxLayout()
        plots_row = QHBoxLayout()

        group_batch = QGroupBox("间歇釜模拟结果")
        batch_layout = QVBoxLayout(group_batch)
        self.mplcanvas_batch = MatplotlibCanvas(self)
        batch_layout.addWidget(self.mplcanvas_batch)
        plots_row.addWidget(group_batch, 1)

        group_cstr = QGroupBox("全混釜模拟结果")
        cstr_layout = QVBoxLayout(group_cstr)
        self.mplcanvas_cstr = MatplotlibCanvas(self)
        cstr_layout.addWidget(self.mplcanvas_cstr)
        plots_row.addWidget(group_cstr, 1)

        sim_area.addLayout(plots_row, 2)

        # 底部：CSTR 示意画布（位于模拟图像画布的下方）
        group_schematic = QGroupBox("带换热夹套的全混釜开车模拟结果图")
        schematic_layout = QVBoxLayout(group_schematic)
        self.reactor = ReactorCanvas(self)
        schematic_layout.addWidget(self.reactor)
        sim_area.addWidget(group_schematic, 1)

        self.central_layout.addLayout(sim_area, 2)

    # 组分配置页
    def _open_components_dialog(self):
        # print(self._component_records)
        dialog = QDialog(self)
        dialog.setWindowTitle("配置组分")
        dialog.resize(1100, 700)

        dialog_layout = QVBoxLayout(dialog)
        page = ComponentsPage(dialog)
        if self._component_records:
            page.set_components(self._component_records)
        else:
            page.set_components(DEFAULT_COMPONENTS)
        dialog_layout.addWidget(page)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, parent=dialog)

        dialog_layout.addWidget(btns)
        
        def dialog_ok():
            try:
                self._component_records = page.get_component_records()
            except Exception:
                QMessageBox.warning(self, "Invalid data", "Please check the component data for validity.")
            self.label_components.setText("已配置 {} 个组分: ".format(len(self._component_records))
                                          + ", ".join(rec.get("name", "") for rec in self._component_records if rec.get("name")))
            dialog.accept()

        btns.accepted.connect(dialog_ok)
        btns.rejected.connect(dialog.reject)
        dialog.exec()

    def _add_reaction_row(self, data: dict):
        row = self.reaction_table.rowCount()
        self.reaction_table.insertRow(row)

        def set_item(col: int, text: str, align_right=False):
            item = QTableWidgetItem(text)
            if align_right:
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.reaction_table.setItem(row, col, item)
            return item

        name_item = set_item(0, (data.get("name") or "(Unnamed)"))
        name_item.setData(Qt.ItemDataRole.UserRole, data)
        set_item(1, data.get("reaction") or "")
        dH = data.get("dH", None)  
        k = data.get("k", None)     
        Ea = data.get("Ea", None)   
        # 以 kJ/mol 显示；内部存储 J/mol
        set_item(2, f"{(dH):.3g}" if dH is not None else "", True)
        set_item(3, f"{k:.3g}" if k is not None else "", True)
        set_item(4, f"{(Ea):.3g}" if Ea is not None else "", True)
        self.reaction_table.selectRow(row)

    def _on_add_reaction(self):
        dialog = ReactionConfigDialog([rec.get("name", "") for rec in self._component_records], self)
        if dialog.exec():
            data = {
                "name": (dialog.reaction_name or "").strip() or "(Unnamed)",
                "reaction": dialog.reaction_str,
                "ref": dialog.ref_species,
                "k": float(dialog.k_value) if dialog.k_value > 0 else None,      
                "Ea": float(dialog.Ea_value) if dialog.Ea_value >= 0 else None,   
                "dH": float(dialog.dH_value) if dialog.dH_value != 0 else None,                            
                "nu_r": dict(dialog.nu_r) if getattr(dialog, "nu_r", None) else None,
                "nu_p": dict(dialog.nu_p) if getattr(dialog, "nu_p", None) else None,
            }
            self._add_reaction_row(data)

    def _on_modify_reaction(self):
        """
        修改当前选中的反应行
        """
        if selected_row := self.reaction_table.selectionModel().selectedRows():
            row_idx = selected_row[0].row()
            item = self.reaction_table.item(row_idx, 0)
            meta = item.data(Qt.ItemDataRole.UserRole) if item else None
            if not isinstance(meta, dict):
                QMessageBox.warning(self, "错误", "选中无效的行。")
                return
            self.reaction_table.removeRow(row_idx)
            dialog = ReactionConfigDialog([rec.get("name", "") for rec in self._component_records], self)
            # 预填充已有数据
            dialog.reaction_name = meta.get("name", "")
            dialog.reaction_str = meta.get("reaction", "")
            dialog.ref_species = meta.get("ref", self._ref_species_fallback)
            dialog.k_value = meta.get("k", 0.0) or 0.0
            dialog.Ea_value = meta.get("Ea", 0.0) or 0.0
            dialog.dH_value = meta.get("dH", 0.0) or 0.0
            dialog.nu_r = dict(meta.get("nu_r") or {})
            dialog.nu_p = dict(meta.get("nu_p") or {})
            if dialog.exec():
                # 更新数据
                meta_updated = {
                    "name": (dialog.reaction_name or "").strip() or "(Unnamed)",
                    "reaction": dialog.reaction_str,
                    "ref": dialog.ref_species,
                    "k": float(dialog.k_value) if dialog.k_value > 0 else None,      
                    "Ea": float(dialog.Ea_value) if dialog.Ea_value >= 0 else None,   
                    "dH": float(dialog.dH_value) if dialog.dH_value != 0 else None,                            
                    "nu_r": dict(dialog.nu_r) if getattr(dialog, "nu_r", None) else None,
                    "nu_p": dict(dialog.nu_p) if getattr(dialog, "nu_p", None) else None,
                }
                # 更新表格显示 
                self._add_reaction_row(meta_updated)
        else:
            QMessageBox.information(self, "错误", "未选中任一行。")

    def _on_delete_selected(self):
        """
        删除当前选中的反应行索引，若无选中则返回 -1
        """
        if selected_row := self.reaction_table.selectionModel().selectedRows():
            self.reaction_table.removeRow(selected_row[0].row())

    def _get_all_reactions(self) -> list[dict]:
        data = []
        for r in range(self.reaction_table.rowCount()):
            item = self.reaction_table.item(r, 0)
            meta = item.data(Qt.ItemDataRole.UserRole) if item else None
            # 若有 nu_r/nu_p 就接受；否则回退依赖 reaction 字符串
            if isinstance(meta, dict) and (
                (meta.get("nu_r") and meta.get("nu_p")) or meta.get("reaction")
            ):
                data.append(meta)
        return data

    def _on_configure_batch(self):
        """
        配置并运行间歇釜模拟的页面
        """
        rx_list = self._get_all_reactions()
        print(rx_list)
        if not rx_list:
            QMessageBox.information(self, "反应配置错误", "请先配置至少一个反应。")
            return
        dialog = BatchConfigDialog(rx_list, self._component_records, self)
        if dialog.exec():
            res = dialog.sim_result or {}
            t = res.get("time") or []
            series = res.get("series") or {}
            temp = res.get("temperature") or None
            if t and series:
                self.mplcanvas_batch.plot_series(t, series, temp=temp, title="间歇釜反应-时间曲线")
                any_series = next(iter(series.values()))
                if any_series:
                    y0, y_end = any_series[0], any_series[-1]
                    X = (y0 - y_end) / y0 if y0 > 0 else 0.0
                    X = max(0.0, min(1.0, X))
                    # self.reactor.set_conversion(X)

    def _on_configure_cstr(self):
        """
        配置并运行 CSTR 模拟（单反应，带换热夹套）
        """
        rx_list = self._get_all_reactions()
        if not rx_list:
            QMessageBox.information(self, "反应配置错误", "请先配置至少一个反应。")
            return
        dialog = CSTRConfigDialog(rx_list, self._component_records, self)
        if dialog.exec():
            res = dialog.sim_result or {}
            t = res.get("time") or []
            series = res.get("series") or res.get("concentrations") or {}
            temp = res.get("temperature") or None
            if t and series:
                self.mplcanvas_cstr.plot_series(t, series, temp=temp, title="全混釜反应-时间曲线")
                # 若对话框返回了进料与反应器参数，则更新示意画布
                inputs = res.get("inputs") or {}
                feed_conc = inputs.get("feed_conc") or inputs.get("Cin_map") or {}
                T_in = inputs.get("T_in")
                reactor_params = inputs.get("reactor") or {}
                if isinstance(series, dict) and isinstance(temp, list) and feed_conc and T_in is not None:
                    self.reactor.set_cstr_series(series, temp, feed_conc, float(T_in), reactor_params)