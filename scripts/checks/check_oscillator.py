#!/usr/bin/env python3
"""Баріонний зсув акустичних коливань (розд. 7, 8): яка формула правильна.

Запуск:  python -X utf8 scripts/checks/check_oscillator.py
Розв'язує  [(1+R) T']' + k^2 T/3 = -k^2 (1+R) Phi/3,  T = Theta_0, Phi = const,
з T(0) = -Phi/2, T'(0) = 0, і порівнює (T + Phi) у кінці з трьома формулами.
Одиниці умовні: eta_rec = 1. Потрібні numpy, scipy.
"""
import numpy as np
from scipy.integrate import solve_ivp, quad

PHI, R_REC = -1.0, 0.62


def run(k, R):
    def rhs(eta, y):                     # y = [T, (1+R) T']
        return [y[1]/(1+R(eta)), -k*k/3*(y[0] + (1+R(eta))*PHI)]
    s = solve_ivp(rhs, (0, 1), [-PHI/2, 0], rtol=1e-10, atol=1e-12)
    rs = quad(lambda e: 1/np.sqrt(3*(1+R(e))), 0, 1)[0]
    return s.y[0, -1] + PHI, np.cos(k*rs)


for name, R in (('R = const = 0.62', lambda e: R_REC), ('R росте від 0 до 0.62', lambda e: R_REC*e)):
    err = {'A: [T0+(1+R)Phi]cos - R Phi': [], 'B: [T0+Phi]cos - R Phi (книга)': [],
           'C: B з множником (1+R)^(-1/4)': []}
    for k in np.linspace(20, 80, 61):
        num, c = run(k, R)
        amp = PHI/2
        for key, val in zip(err, ((amp + R_REC*PHI)*c, amp*c, amp*(1+R_REC)**-.25*c)):
            err[key].append(num - (val - R_REC*PHI))
    print(name)
    for key, e in err.items():
        print(f'   {key:<34} середньокв. похибка / |Phi| = {np.sqrt(np.mean(np.square(e))):.3f}')
