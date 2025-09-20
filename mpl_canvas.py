from PyQt6.QtWidgets import QWidget, QVBoxLayout
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib import rcParams, font_manager

# 这部分代码是为了让 matplotlib 能正确显示中文
candidates = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Heiti SC",
    "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Source Han Sans CN",
    "STHeiti", "Songti SC", "Arial Unicode MS"
]
available = {f.name for f in font_manager.fontManager.ttflist}
for name in candidates:
    if name in available:
        rcParams["font.family"] = "sans-serif"
        rcParams["font.sans-serif"] = [name] + rcParams.get("font.sans-serif", [])
        break
rcParams["axes.unicode_minus"] = False

class MatplotlibCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.fig = Figure(figsize=(5, 3), tight_layout=True)
        self.canvas = FigureCanvas(self.fig)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def plot_series(self, t, series: dict[str, list[float]], temp: list[float] | None = None,
                    title="浓度(温度)-时间曲线", xlabel="时间(s)", ylabel="浓度 (mol/m^3)", y2label="温度 (K)"):
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        lines = []
        labels = []
        for name, y in (series or {}).items():
            if not t or not y or len(t) != len(y):
                continue
            ln, = ax.plot(t, y, label=name)
            lines.append(ln)
            labels.append(name)
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.grid(True, alpha=0.3)

        if temp and t and len(temp) == len(t):
            ax2 = ax.twinx()
            ln2, = ax2.plot(t, temp, color="tab:red", linewidth=2.0, label="温度", linestyle="--")
            ax2.set_ylabel(y2label, color="tab:red")
            ax2.tick_params(axis='y', labelcolor="tab:red")
            lines.append(ln2)
            labels.append("温度")
        ax.legend(lines, labels, loc="best")
        self.canvas.draw()