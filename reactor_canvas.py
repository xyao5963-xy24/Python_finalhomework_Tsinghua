from PyQt6.QtWidgets import QWidget, QMessageBox
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QPainterPath, QPolygonF
from PyQt6.QtCore import Qt, QRectF, QPointF

class ReactorCanvas(QWidget):
    """
    可视化CSTR反应器的绘图组件
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 240)

        # 流股数据
        self._feed_conc: dict[str, float] = {}
        self._feed_T: float | None = None

        self._prod_conc: dict[str, float] = {}
        self._prod_T: float | None = None

        self._Tc_in: float | None = None
        self._Tc_out: float | None = None

        # 命中区域（点击判定）
        self._hit_paths: dict[str, QPainterPath] = {}

    # ---------------------- 外部数据接口 ----------------------
    def set_cstr_streams(
        self,
        feed_conc: dict[str, float] | None,
        T_in: float | None,
        product_conc: dict[str, float] | None,
        T_out: float | None,
        T_c_in: float | None,
        T_c_out: float | None
    ):
        self._feed_conc = dict(feed_conc or {})
        self._feed_T = float(T_in) if T_in is not None else None
        self._prod_conc = dict(product_conc or {})
        self._prod_T = float(T_out) if T_out is not None else None
        self._Tc_in = float(T_c_in) if T_c_in is not None else None
        self._Tc_out = float(T_c_out) if T_c_out is not None else None
        self.update()

    def set_cstr_series(
        self,
        conc_series: dict[str, list[float]],
        T_series: list[float],
        feed_conc: dict[str, float],
        T_in: float,
        reactor: dict[str, float]
    ):
        """
        从模拟结果序列设置可视化：
        - 出料浓度取各物种的末点
        - 出料温度取末点
        - 冷却介质出口温度按与仿真中一致的解析公式估算：
            Lambda = U*A/2/(m_dot_c*cp_c)
            T_c,out = (Lambda*T_c,in + T_reactor) / (1+Lambda)
        """
        product_conc = {k: (v[-1] if v else 0.0) for k, v in (conc_series or {}).items()}
        T_out = float(T_series[-1]) if T_series else float(T_in)

        U = float(reactor.get("U", 500.0))
        A = float(reactor.get("A", 20.0))
        m_dot_c = float(reactor.get("m_dot_c", 10.0))
        cp_c = float(reactor.get("cp_c", 4180.0))
        T_c_in = float(reactor.get("T_c_in", 298.15))
        if m_dot_c > 0.0 and cp_c > 0.0 and U * A > 0.0:
            Lambda = (U * A) / 2.0 / (m_dot_c * cp_c)
            T_c_out = (Lambda * T_c_in + T_out) / (1.0 + Lambda)
        else:
            T_c_out = T_c_in

        self.set_cstr_streams(feed_conc, T_in, product_conc, T_out, T_c_in, T_c_out)

    def _draw_cylinder(self, p: QPainter, rect: QRectF):
        radius = min(rect.width(), rect.height()) * 0.2
        p.setPen(QPen(QColor(60, 60, 60), 2))
        p.setBrush(QBrush(QColor(230, 230, 235)))
        p.drawRoundedRect(rect, radius, radius)

    def _arrow_path(self, start: QPointF, end: QPointF, width: float = 10.0, head_len: float = 20.0) -> QPainterPath:
        """
        返回从 start 指向 end 的实心箭头路径（带矩形杆与三角箭头）
        """
        vec = QPointF(end.x() - start.x(), end.y() - start.y())
        L = max(1e-6, (vec.x() ** 2 + vec.y() ** 2) ** 0.5)
        ux, uy = vec.x() / L, vec.y() / L
        # 垂直单位向量
        vx, vy = -uy, ux

        shaft_len = max(0.0, L - head_len)
        # 杆四角
        p1 = QPointF(start.x() + vx * (width / 2), start.y() + vy * (width / 2))
        p2 = QPointF(start.x() - vx * (width / 2), start.y() - vy * (width / 2))
        p3 = QPointF(start.x() + ux * shaft_len - vx * (width / 2), start.y() + uy * shaft_len - vy * (width / 2))
        p4 = QPointF(start.x() + ux * shaft_len + vx * (width / 2), start.y() + uy * shaft_len + vy * (width / 2))

        # 箭头三角
        tip = QPointF(end.x(), end.y())
        left = QPointF(start.x() + ux * shaft_len - vx * head_len * 0.6, start.y() + uy * shaft_len - vy * head_len * 0.6)
        right = QPointF(start.x() + ux * shaft_len + vx * head_len * 0.6, start.y() + uy * shaft_len + vy * head_len * 0.6)

        path = QPainterPath()
        # 杆
        poly_shaft = QPolygonF([p1, p2, p3, p4])
        path.addPolygon(poly_shaft)
        # 头
        poly_head = QPolygonF([left, tip, right])
        path.addPolygon(poly_head)
        path.closeSubpath()
        return path

    def paintEvent(self, event):
        self._hit_paths.clear()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        W, H = self.width(), self.height()
        margin = 30
        # 将模拟CSTR的圆柱宽度设置为页面宽度的 1/3，并居中显示
        available_width = max(1.0, W - 2 * margin)
        cylinder_width = available_width / 3.0
        cylinder_h = H - 2 * margin
        x0 = (W - cylinder_width) / 2.0
        y0 = margin
        vessel_rect = QRectF(x0, y0, cylinder_width, cylinder_h)

        # 反应器（圆柱示意）
        self._draw_cylinder(p, vessel_rect)

        # 箭头位置计算
        top_y = vessel_rect.top() + vessel_rect.height() * 0.1
        bottom_y = vessel_rect.bottom() - vessel_rect.height() * 0.1
        left_x = vessel_rect.left()
        right_x = vessel_rect.right()

        feed_start = QPointF(left_x - 80, top_y)
        feed_end = QPointF(left_x + 5, top_y)
        feed_path = self._arrow_path(feed_start, feed_end, width=12, head_len=20)
        p.setBrush(QColor(70, 140, 240))
        p.setPen(QPen(QColor(30, 100, 200), 1.5))
        p.drawPath(feed_path)
        self._hit_paths["feed"] = feed_path
        p.setPen(QColor(30, 30, 30))
        p.drawText(feed_start + QPointF(-5, -8), "Feed")

        prod_start = QPointF(right_x - 5, bottom_y)
        prod_end = QPointF(right_x + 80, bottom_y)
        prod_path = self._arrow_path(prod_start, prod_end, width=12, head_len=20)
        p.setBrush(QColor(80, 190, 120))
        p.setPen(QPen(QColor(40, 140, 90), 1.5))
        p.drawPath(prod_path)
        self._hit_paths["product"] = prod_path
        p.setPen(QColor(30, 30, 30))
        p.drawText(prod_end + QPointF(-30, -8), "Product")

        cin_start = QPointF(left_x - 80, bottom_y)
        cin_end = QPointF(left_x + 5, bottom_y)
        cin_path = self._arrow_path(cin_start, cin_end, width=10, head_len=18)
        p.setBrush(QColor(70, 140, 240))                
        p.setPen(QPen(QColor(30, 100, 200), 1.5))       
        p.drawPath(cin_path)
        self._hit_paths["cool_in"] = cin_path
        p.setPen(QColor(30, 30, 30))
        p.drawText(cin_start + QPointF(-28, -8), "Cool in")

        cout_start = QPointF(right_x - 5, top_y)
        cout_end = QPointF(right_x + 80, top_y)
        cout_path = self._arrow_path(cout_start, cout_end, width=10, head_len=18)
        p.setBrush(QColor(70, 140, 240))                
        p.setPen(QPen(QColor(30, 100, 200), 1.5))       
        p.drawPath(cout_path)
        self._hit_paths["cool_out"] = cout_path
        p.setPen(QColor(30, 30, 30))
        p.drawText(cout_end + QPointF(-38, -8), "Cool out")

        p.end()

    def _format_stream_info(self, title: str, conc: dict[str, float] | None, T: float | None) -> str:
        lines = [title]
        if conc:
            # 按浓度降序显示
            for k, v in sorted(conc.items(), key=lambda kv: kv[1], reverse=True):
                lines.append(f"  {k}: {v:.6g} mol/m^3")
        else:
            lines.append("  无浓度数据")
        if T is not None:
            lines.append(f"  温度: {float(T):.2f} K")
        else:
            lines.append("  温度: 未知")
        return "\n".join(lines)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        pos = event.position() if hasattr(event, "position") else event.localPos()
        clicked_key = None
        for key, path in self._hit_paths.items():
            if path.contains(QPointF(pos.x(), pos.y())):
                clicked_key = key
                break
        if not clicked_key:
            return

        if clicked_key == "feed":
            text = self._format_stream_info("进料 Feed", self._feed_conc, self._feed_T)
        elif clicked_key == "product":
            text = self._format_stream_info("出料 Product", self._prod_conc, self._prod_T)
        elif clicked_key == "cool_in":
            text = self._format_stream_info("冷却介质入口", None, self._Tc_in)
        else:
            text = self._format_stream_info("冷却介质出口", None, self._Tc_out)

        QMessageBox.information(self, "流股信息", text)