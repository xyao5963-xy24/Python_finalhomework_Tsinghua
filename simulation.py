import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端，避免PyCharm后端问题
from typing import Dict, Tuple, List, Callable,Union
import numpy as np
import matplotlib.pyplot as plt
import time
import math
import matplotlib as mpl
# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']  # 使用黑体
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
RGAS = 8.314462618  # J/mol/K
TREF = 298.15  # K

class OdeSolver:

    def __init__(self):
        pass

    def rk2(
            self,
            f: Callable[[float, np.ndarray], np.ndarray],
            y0: np.ndarray,
            tspan: Tuple[float, float],
            h: float
    ) -> Tuple[np.ndarray, np.ndarray]:
        tstart, tend = tspan
        t = np.arange(tstart, tend + h, h)
        n = len(t)
        y = np.zeros((n, len(y0)))
        y[0] = y0
        for i in range(n - 1):
            tn = t[i]
            yn = y[i]
            k1 = f(tn, yn)
            k2 = f(tn + h, yn + h * k1)
            y[i + 1] = yn + (h / 2) * (k1 + k2)
            # --- 新增的修正代码 ---
            # 浓度值不能为负，强制设为0
            y[i + 1][:-1] = np.maximum(y[i + 1][:-1], 0)
            # --- 修正代码结束 ---
        return t, y

    '''另写一例
    def rk2(
        self,
        f: Callable[[float, np.ndarray], np.ndarray],
        y0: np.ndarray,
        tspan: Tuple[float, float],
        h: float
    ) -> Tuple[np.ndarray, np.ndarray]:
    tstart, tend = tspan
    t = np.arange(tstart, tend + h, h)
    n = len(t)
    y = np.zeros((n, len(y0)))
    y[0] = y0
    for i in range(n - 1):
        tn = t[i]
        yn = y[i]
        k1 = f(tn, yn)
        k2 = f(tn + h / 2, yn + (h / 2) * k1)      
        y[i + 1] = yn + h * k2
    return t, y'''

    def irk(self, f: Callable, y0: np.ndarray, tspan: Tuple[float, float], h: float = 0.1) -> Tuple[
        np.ndarray, np.ndarray]:
        t0, tf = tspan
        t = np.arange(t0, tf + h, h)
        n = len(t)
        y = np.zeros((n, len(y0)))
        y[0] = y0
        gamma = 0.5 - np.sqrt(3) / 6
        a = np.array([[0.25, 0.25 - np.sqrt(3) / 6],
                      [0.25 + np.sqrt(3) / 6, 0.25]])
        b = np.array([0.5, 0.5])
        c = np.array([0.5 - np.sqrt(3) / 6, 0.5 + np.sqrt(3) / 6])
        max_iter = 100
        tol = 1e-4
        warning_count = 0
        max_warnings = 5
        for i in range(n - 1):
            tn = t[i]
            yn = y[i]
            if i > 0:
                k1 = f(tn, yn)
                Y1 = yn + h * gamma * k1
                Y2 = yn + h * (1 - gamma) * k1
            else:
                k1 = f(tn, yn)
                Y1 = yn + h * gamma * k1
                Y2 = yn + h * (1 - gamma) * k1
            converged = False
            for iter_count in range(max_iter):
                Y1_old = Y1.copy()
                Y2_old = Y2.copy()
                K1 = f(tn + h * c[0], Y1)
                K2 = f(tn + h * c[1], Y2)
                Y1 = yn + h * (a[0, 0] * K1 + a[0, 1] * K2)
                Y2 = yn + h * (a[1, 0] * K1 + a[1, 1] * K2)
                if np.linalg.norm(Y1 - Y1_old) < tol and np.linalg.norm(Y2 - Y2_old) < tol:
                    converged = True
                    break
            if not converged:
                if warning_count < max_warnings:
                    print(f"Warning: Gauss-Legendre method did not converge at t={tn:.6f} (iter={iter_count})")
                    warning_count += 1
                h_new = h * 0.5
                if h_new < 1e-8:
                    if warning_count < max_warnings:
                        print(f"Warning: Step size too small at t={tn}, using previous solution")
                        warning_count += 1
                    y[i + 1] = yn
                else:
                    t_sub, y_sub = self.rkgl(f, yn, (tn, tn + h), h_new)
                    y[i + 1] = y_sub[-1]
                continue
            y[i + 1] = yn + h * (b[0] * K1 + b[1] * K2)

        return t, y

    def rk45(self, f: Callable, y0: np.ndarray, tspan: Tuple[float, float],
                     h0: float = 0.1, rtol: float = 1e-6, atol: float = 1e-8,
                     hmin: float = 1e-8, hmax: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
        t0, tf = tspan
        t = [t0]
        y = [y0]
        h = h0
        a = np.array([
            [0, 0, 0, 0, 0],
            [1 / 4, 0, 0, 0, 0],
            [3 / 32, 9 / 32, 0, 0, 0],
            [1932 / 2197, -7200 / 2197, 7296 / 2197, 0, 0],
            [439 / 216, -8, 3680 / 513, -845 / 4104, 0],
            [-8 / 27, 2, -3544 / 2565, 1859 / 4104, -11 / 40]
        ])
        b4 = np.array([25 / 216, 0, 1408 / 2565, 2197 / 4104, -1 / 5, 0])
        b5 = np.array([16 / 135, 0, 6656 / 12825, 28561 / 56430, -9 / 50, 2 / 55])
        c = np.array([0, 1 / 4, 3 / 8, 12 / 13, 1, 1 / 2])
        while t[-1] < tf:
            tn = t[-1]
            yn = y[-1]
            K = []
            for i in range(6):
                y_sum = yn.copy()
                for j in range(i):
                    y_sum += h * a[i, j] * K[j]
                K.append(f(tn + h * c[i], y_sum))
            y4 = yn + h * np.dot(b4, K)
            y5 = yn + h * np.dot(b5, K)
            delta = np.linalg.norm(y5 - y4)
            if delta > 0:
                r = 0.8 * (rtol / delta) ** (1 / 5)
            else:
                r = 2.0
            r = min(max(r, 0.1), 5.0)
            h_new = h * r
            if h_new < hmin:
                print(f"Warning: Step size below minimum at t={tn}")
                h_new = hmin
            if h_new > hmax:
                h_new = hmax
            if delta <= rtol:
                t.append(tn + h)
                y.append(y5)
                if t[-1] >= tf:
                    break
            h = h_new
        return np.array(t), np.array(y)

def robertson(t, y):
    C1, C2, C3 = y
    C1 = np.clip(C1, 0, 1e6)
    C2 = np.clip(C2, 0, 1e6)
    C3 = np.clip(C3, 0, 1e6)
    term1 = 1e4 * C2 * C3
    term1 = np.clip(term1, -1e6, 1e6)
    term2 = 3e7 * C2 ** 2
    term2 = np.clip(term2, -1e6, 1e6)
    dC1dt = -0.04 * C1 + term1
    dC2dt = 0.04 * C1 - term1 - term2
    dC3dt = term2
    max_deriv = 1e6
    dC1dt = np.clip(dC1dt, -max_deriv, max_deriv)
    dC2dt = np.clip(dC2dt, -max_deriv, max_deriv)
    dC3dt = np.clip(dC3dt, -max_deriv, max_deriv)
    return np.array([dC1dt, dC2dt, dC3dt])

def solve_robertson():
    print("Robertson动力学方程求解程序")
    print("=" * 50)
    y0 = np.array([1.0, 0.0, 0.0])
    tspan = (0.0, 10.0)
    solver = OdeSolver()

    print("使用二阶显式R-K法求解...")
    start_time = time.time()
    t_rk2, y_rk2 = solver.rk2(robertson, y0, tspan, 1e-4)
    rk2_time = time.time() - start_time
    print(f"二阶显式R-K法计算时间: {rk2_time:.4f} 秒")

    print("使用G-L法求解...")
    start_time = time.time()
    t_gl, y_gl = solver.irk(robertson, y0, tspan, 1e-4)
    gl_time = time.time() - start_time
    print(f"G-L法计算时间: {gl_time:.4f} 秒")

    print("使用R-K-F自适应步长法求解...")
    start_time = time.time()
    t_rkf, y_rkf = solver.rk45(robertson, y0, tspan, atol=1e-6, rtol=1e-3)
    rkf_time = time.time() - start_time
    print(f"R-K-F自适应步长法计算时间: {rkf_time:.4f} 秒")

    plt.figure(figsize=(10, 6))
    plt.plot(t_rk2, y_rk2[:, 0], label='C1 (RK2)')
    plt.plot(t_rk2, y_rk2[:, 1], label='C2 (RK2)')
    plt.plot(t_rk2, y_rk2[:, 2], label='C3 (RK2)')
    plt.plot(t_gl, y_gl[:, 0], '--', label='C1 (G-L)')
    plt.plot(t_gl, y_gl[:, 1], '--', label='C2 (G-L)')
    plt.plot(t_gl, y_gl[:, 2], '--', label='C3 (G-L)')
    plt.plot(t_rkf, y_rkf[:, 0], ':', label='C1 (R-K-F)')
    plt.plot(t_rkf, y_rkf[:, 1], ':', label='C2 (R-K-F)')
    plt.plot(t_rkf, y_rkf[:, 2], ':', label='C3 (R-K-F)')
    plt.xlabel('时间')
    plt.ylabel('浓度')
    plt.title('Robertson动力学方程求解结果')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig('robertson_solution.png')
    plt.close()
    print("结果已保存为 robertson_solution.png")

def lotkavolterra(t, y, alpha=1.0, beta=0.1, gamma=1.5, delta=0.075):
    x, y_pop = y
    max_val = 1e10
    x = np.clip(x, 0, max_val)
    y_pop = np.clip(y_pop, 0, max_val)
    dxdt = alpha * x - beta * x * y_pop
    dydt = delta * x * y_pop - gamma * y_pop
    max_deriv = 1e8
    dxdt = np.clip(dxdt, -max_deriv, max_deriv)
    dydt = np.clip(dydt, -max_deriv, max_deriv)
    return np.array([dxdt, dydt])

def task1():
    print("\nLotka-Volterra方程求解 - 任务1")
    print("=" * 50)
    y0 = np.array([10.0, 5.0])
    tspan = (0.0, 15.0)
    alpha, beta, gamma, delta = 1.0, 0.1, 1.5, 0.075
    solver = OdeSolver()

    print("使用二阶显式R-K法求解...")
    start_time = time.time()
    t_rk2, y_rk2 = solver.rk2(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0, tspan, 0.1)
    rk2_time = time.time() - start_time
    print(f"二阶显式R-K法计算时间: {rk2_time:.4f} 秒")

    print("使用G-L法求解...")
    start_time = time.time()
    t_gl, y_gl = solver.irk(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0, tspan, 0.1)
    gl_time = time.time() - start_time
    print(f"G-L法计算时间: {gl_time:.4f} 秒")

    print("使用R-K-F自适应步长法求解...")
    start_time = time.time()
    t_rkf, y_rkf = solver.rk45(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0, tspan)
    rkf_time = time.time() - start_time
    print(f"R-K-F自适应步长法计算时间: {rkf_time:.4f} 秒")

    plt.figure(figsize=(10, 6))
    plt.plot(t_rk2, y_rk2[:, 0], label='猎物 (RK2)')
    plt.plot(t_rk2, y_rk2[:, 1], label='捕食者 (RK2)')
    plt.plot(t_gl, y_gl[:, 0], '--', label='猎物 (G-L)')
    plt.plot(t_gl, y_gl[:, 1], '--', label='捕食者 (G-L)')
    plt.plot(t_rkf, y_rkf[:, 0], ':', label='猎物 (R-K-F)')
    plt.plot(t_rkf, y_rkf[:, 1], ':', label='捕食者 (R-K-F)')
    plt.xlabel('时间')
    plt.ylabel('种群数量')
    plt.title('Lotka-Volterra方程求解结果（任务1）')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    plt.savefig('lotkavolterra_task1.png')
    plt.close()
    print("结果已保存为 lotkavolterra_task1.png")

def task2():
    print("\nLotka-Volterra方程求解 - 任务2")
    print("=" * 50)
    alpha, beta, gamma, delta = 1.0, 0.1, 1.5, 0.075
    t_final = 15.0
    initial_conditions = [
        (10.0, 5.0),
        (12.0, 5.0),
        (10.0, 7.0),
        (8.0, 3.0),
        (15.0, 10.0)
    ]
    solver = OdeSolver()
    plt.figure(figsize=(10, 8))

    for i, (x0, y0) in enumerate(initial_conditions):
        y0_vec = np.array([x0, y0])
        t, y = solver.rk45(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0_vec, (0.0, t_final))
        plt.plot(y[:, 0], y[:, 1], label=f'初始条件 ({x0}, {y0})')
        plt.plot(y[0, 0], y[0, 1], 'o')  # 起点
        plt.plot(y[-1, 0], y[-1, 1], 's')  # 终点
    plt.xlabel('猎物数量')
    plt.ylabel('捕食者数量')
    plt.title('不同初始条件下的相空间轨迹（任务2）')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig('lotkavolterra_task2.png')
    plt.close()
    print("结果已保存为 lotkavolterra_task2.png")

def task3():
    print("\nLotka-Volterra方程求解 - 任务3")
    print("=" * 50)
    alpha, beta, gamma, delta = 0.8, 0.05, 1.2, 0.03
    y0 = np.array([15.0, 8.0])
    tspan = (0.0, 20.0)
    solver = OdeSolver()

    print("使用二阶显式R-K法求解...")
    start_time = time.time()
    t_rk2, y_rk2 = solver.rk2(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0, tspan, 0.1)
    rk2_time = time.time() - start_time
    print(f"二阶显式R-K法计算时间: {rk2_time:.4f} 秒")

    print("使用G-L法求解...")
    start_time = time.time()
    t_gl, y_gl = solver.irk(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0, tspan, 0.1)
    gl_time = time.time() - start_time
    print(f"G-L法计算时间: {gl_time:.4f} 秒")

    print("使用R-K-F自适应步长法求解...")
    start_time = time.time()
    t_rkf, y_rkf = solver.rk45(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0, tspan)
    rkf_time = time.time() - start_time
    print(f"R-K-F自适应步长法计算时间: {rkf_time:.4f} 秒")

    plt.figure(figsize=(10, 6))
    plt.plot(t_rk2, y_rk2[:, 0], label='猎物 (RK2)')
    plt.plot(t_rk2, y_rk2[:, 1], label='捕食者 (RK2)')
    plt.plot(t_gl, y_gl[:, 0], '--', label='猎物 (G-L)')
    plt.plot(t_gl, y_gl[:, 1], '--', label='捕食者 (G-L)')
    plt.plot(t_rkf, y_rkf[:, 0], ':', label='猎物 (R-K-F)')
    plt.plot(t_rkf, y_rkf[:, 1], ':', label='捕食者 (R-K-F)')
    plt.xlabel('时间')
    plt.ylabel('种群数量')
    plt.title('Lotka-Volterra方程求解结果（任务3）')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig('lotkavolterra_task3_1.png')
    plt.close()
    print("结果已保存为 lotkavolterra_task3_1.png")
    t_final = 15.0
    initial_conditions = [
        (10.0, 5.0),
        (12.0, 5.0),
        (10.0, 7.0),
        (8.0, 3.0),
        (15.0, 10.0)
    ]
    plt.figure(figsize=(10, 8))

    for i, (x0, y0) in enumerate(initial_conditions):
        y0_vec = np.array([x0, y0])
        t, y = solver.rk45(lambda t, y: lotkavolterra(t, y, alpha, beta, gamma, delta), y0_vec, (0.0, t_final))
        plt.plot(y[:, 0], y[:, 1], label=f'初始条件 ({x0}, {y0})')
        plt.plot(y[0, 0], y[0, 1], 'o')  # 起点
        plt.plot(y[-1, 0], y[-1, 1], 's')  # 终点
    plt.xlabel('猎物数量')
    plt.ylabel('捕食者数量')
    plt.title('不同初始条件下的相空间轨迹（任务3）')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig('lotkavolterra_task3_2.png')
    plt.close()
    print("结果已保存为 lotkavolterra_task3_2.png")

class SimulationService:

    def __init__(self):
        self.results = None
        self._ode_solver = OdeSolver()

    def run_batch_simulation(
            self,
            mass_map: Dict[str, float],
            reactions: List[Dict],
            cp_map: Dict[str, float] | None,
            mw_map: Dict[str, float],
            rho_map: Dict[str, float],
            T_feed: Dict[str, float],
            total_time: float = 10.0,
            steps: int = 400,
            solver: str = "RK45"
    ) -> Dict:
        species = list(mass_map.keys())
        n_species = len(species)
        t_span = (0, total_time)
        h = total_time / steps

        initial_concentration = np.zeros(n_species)
        mass, mw, rho = [], [], []
        total_volume, total_mass = 0, 0

        for i in range(n_species):
            mass.append(mass_map[species[i]])
            mw.append(mw_map[species[i]])
            rho.append(rho_map[species[i]])
            total_mass += mass[i]
            total_volume += mass[i] / rho[i]

        for j in range(n_species):
            initial_concentration[j] = mass[j] * 1000 / mw[j] / total_volume

        initial_temperature = sum(mass_map[sp] * T_feed[sp] for sp in species) / total_mass
        y0 = np.concatenate([initial_concentration, [initial_temperature]])

        if cp_map is not None:
            cp_array = np.array([cp_map[sp] for sp in species])
        else:
            cp_array = None

        def func(t: float, y: np.ndarray) -> np.ndarray:
            C = y[:n_species]
            T = y[-1]

            dC_dt = np.zeros(n_species)
            dT_dt = 0.0

            if cp_array is not None:
                total_heat_capacity = total_volume * np.sum(C * cp_array)
            else:
                total_heat_capacity = 1

            for reaction in reactions:
                k0 = reaction['k']
                dH = reaction.get('dH', 0.0)
                Ea = reaction['Ea']

                if T <= 0:
                    raise ValueError(f"温度必须大于0，当前值: {T} K")

                R = 8.314  # J/(mol·K)
                Ea_joules = Ea * 1000 if Ea > 100 else Ea

                k = k0 * np.exp(-Ea_joules / (R * T))
                r = k

                for reactant in reaction['nu_r'].keys():
                    idx = species.index(reactant)
                    r *= C[idx] ** reaction['nu_r'][reactant]

                for reactant, nu in reaction['nu_r'].items():
                    idx = species.index(reactant)
                    dC_dt[idx] -= nu * r

                for product, nu in reaction['nu_p'].items():
                    idx = species.index(product)
                    dC_dt[idx] += nu * r

                if cp_array is not None and total_heat_capacity > 0:
                    dT_dt += (-dH * r * total_volume) / total_heat_capacity

            return np.concatenate([dC_dt, [dT_dt]])

        try:
            if solver == "RK2":
                t, y = self._ode_solver.rk2(func, y0, t_span, h)
            elif solver == "IRK":
                t, y = self._ode_solver.irk(func, y0, t_span, h)
            elif solver == "RK45":
                t, y = self._ode_solver.rk45(func, y0, t_span)
            else:
                raise RuntimeError(f"未知的求解器: {solver}")
        except Exception as e:
            raise RuntimeError(f"ODE求解失败: {str(e)}")

        concentrations = {}
        for i, sp in enumerate(species):
            concentrations[sp] = y[:, i].tolist()
        temperature = y[:, -1].tolist()

        return {
            'time': t.tolist(),
            'concentrations': concentrations,
            'temperature': temperature
        }

    def run_cstr_simulation(
            self,
            feed_conc: Dict[str, float],
            reaction: Dict,
            cp_map: Dict[str, float] | None,
            F_in: float,
            T_in: float,
            reactor: Dict[str, float],
            total_time: float = 200.0,
            steps: int = 2000,
            solver: str = "RK45"
    ) -> Dict:

        V = reactor.get('V', 1.0)
        U = reactor.get('U', 0.0)
        A = reactor.get('A', 10.0)
        T_jacket_in = reactor.get('T_jacket_in', 298.15)
        rho_jacket = 1000.0
        cp_jacket = 4180.0

        species = list(feed_conc.keys())
        n_species = len(species)
        y0 = [feed_conc.get(s, 0.0) for s in species]
        y0.append(T_in)
        y0 = np.array(y0)

        def cstr_ode(t: float, y: np.ndarray) -> np.ndarray:
            conc = y[:n_species]
            T = y[-1]

            conc_dict = {species[i]: conc[i] for i in range(n_species)}

            k0 = reaction['k']
            Ea = reaction['Ea']
            R = 8.314
            k = k0 * np.exp(-Ea / (R * T))

            r = k
            for reactant, nu in reaction['nu_r'].items():
                idx = species.index(reactant)
                r *= conc[idx] ** nu

            dC_dt = np.zeros(n_species)
            for i, s in enumerate(species):
                C_in = feed_conc.get(s, 0.0)
                nu_i = reaction['nu_p'].get(s, 0) - reaction['nu_r'].get(s, 0)
                dC_dt[i] = (F_in / V) * (C_in - conc[i]) + nu_i * r

            dH = reaction['dH']  # J/mol
            Cp_mix = np.sum(np.array([cp_map[s] for s in species]) * conc) / np.sum(conc) if cp_map else 4180.0
            rho_mix = 1000.0

            Q_jacket = U * A * (T - T_jacket_in)

            dT_dt = (F_in / V) * (T_in - T) + \
                    (-dH * r) / (rho_mix * Cp_mix) - \
                    Q_jacket / (V * rho_mix * Cp_mix)

            return np.concatenate([dC_dt, [dT_dt]])

        try:
            solver_func = getattr(self._ode_solver, solver.lower())

            if solver == "RK45":
                t, y = solver_func(cstr_ode, y0, (0.0, total_time))
            else:
                h = total_time / steps
                t, y = solver_func(cstr_ode, y0, (0.0, total_time), h=h)
        except Exception as e:
            raise RuntimeError(f"ODE求解失败: {str(e)}")

        concentrations = {}
        for i, sp in enumerate(species):
            concentrations[sp] = y[:, i].tolist()
        temperature = y[:, -1].tolist()

        return {
            'time': t.tolist(),
            'concentrations': concentrations,
            'temperature': temperature
        }

if __name__ == "__main__":
    print("Robertson动力学方程求解程序")
    print("=" * 50)
    solve_robertson()
    print("Lotka-Volterra方程求解程序")
    print("=" * 50)
    task1()
    task2()
    task3()
    print("\n所有任务已完成！")