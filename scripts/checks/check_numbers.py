#!/usr/bin/env python3
"""Перерахунок числових оцінок книги (Planck 2018, TT,TE,EE+lowE+lensing).

Запуск:  python -X utf8 scripts/checks/check_numbers.py
Друкує обчислене значення, а поруч -- де це число стоїть у книзі.
Потрібен лише numpy.
"""
from math import pi, sqrt, log, exp, degrees
import numpy as np

C = 299792.458                      # км/с
H0, OM, OR = 67.36, 0.3153, 9.2e-5
OL = 1 - OM - OR
MPC_KM, GYR_S = 3.0857e19, 3.15576e16
MPL = 2.435e18                      # редукована маса Планка, ГеВ
HBAR_GEV_S, HBARC_GEV_M = 6.582e-25, 1.973e-16
T0_GEV = 2.7255 * 8.617e-14

trap = getattr(np, 'trapezoid', None) or np.trapz


def E(z, om=OM):
    return np.sqrt(OR*(1+z)**4 + om*(1+z)**3 + 1 - om - OR)


def d_c(z1, z2, h0=H0, om=OM, n=100001):
    """Супутня відстань між z1 і z2, Мпк."""
    x = np.linspace(log(1+z1), log(1+z2), n)
    z = np.exp(x) - 1
    return C/h0*trap((1+z)/E(z, om), x)


def d_v(z, h0=H0, om=OM):
    return (z*d_c(0, z, h0, om)**2*C/(h0*E(z, om)))**(1/3)


def r_s(z, wb=0.02237):
    """Супутній звуковий горизонт на момент z, Мпк."""
    x = np.linspace(log(1+z), log(1e9), 400001)
    zz = np.exp(x) - 1
    R = 31500*wb*(2.7255/2.7)**-4/(1+zz)
    return C/H0*trap((1+zz)/E(zz)/np.sqrt(3*(1+R)), x)


def age(h0, om):
    a = np.linspace(0, 1, 2000001)[1:]
    f = 1/(a*np.sqrt(OR*a**-4 + om*a**-3 + 1 - om - OR))
    return trap(f, a)/h0*MPC_KM/GYR_S


def line(what, value, where):
    print(f'{what:<46} {value:<26} {where}')


print('--- Фон (розд. 1, дод. A)')
line('вік t0, млрд р.', f'{age(H0, OM):.3f}', 'дод. A: 13.797')
zz = np.linspace(1, 2.5, 751)
da = [d_c(0, z, n=4001)/(1+z) for z in zz]
i = int(np.argmax(da))
line('максимум d_A', f'{da[i]:.0f} Мпк при z={zz[i]:.2f}', 'розд. 1: z=1.6')
z_h = next(z for z in np.arange(1.3, 1.7, .001) if d_c(0, z, n=4001) > C/H0)
line('d_C = c/H0 при z', f'{z_h:.2f}', 'розд. 1: z>~1.5')
d_star, chi = d_c(0, 1090), d_c(1090, 1e9)
th = chi/d_star
line('кут причинної області', f'{degrees(th):.2f} град', 'розд. 1, 2: ~1.2')
line('кількість таких областей 4/theta^2', f'{4/th**2:.1e}', 'розд. 1, 2: ~1e4')
grow = (1.4e32/9.3e3)**2*3400
line('ріст |Omega-1| від Планка до сьогодні', f'{grow:.1e}', '')
line('відхилення 1e-58 стає ~1 при 1+z', f'{grow/1e58:.0f}', 'розд. 1: стиснення з z~100')

print('\n--- Звуковий горизонт (розд. 7, 8)')
line('r_s(z*=1090), Мпк', f'{r_s(1089.9):.1f}', '')
line('r_d(z_d=1060), Мпк', f'{r_s(1059.9):.1f}', 'розд. 7: 144 при eta_rec, 147 при z_d')

print('\n--- Інфляція (розд. 2, дод. A, B)')
v14 = (1.5*pi**2*2.1e-9*0.036)**.25*MPL
line('V^1/4 при r=0.036, ГеВ', f'{v14:.2e}', 'дод. A: <~1.4e16')
line('T_reh при миттєвому розігріві, ГеВ', f'{v14*(30/(pi**2*106.75))**.25:.1e}', 'розд. 2: 5.8e15; дод. B: 6e15')
t_reh = 1e15
hinf = pi/3*sqrt(106.75/10)*t_reh**2/MPL
line('60/H при T=1e15, с', f'{60/hinf*HBAR_GEV_S:.1e}', 'розд. 2: 3e-35')
line('1/H при T=1e15, м', f'{HBARC_GEV_M/hinf:.1e}', '')
r_end = 14e3*3.0857e22*T0_GEV/t_reh
line('видимий Всесвіт у кінці інфляції, м', f'{r_end:.2f}', 'розд. 2: ~0.1 м')
line('він же за 60 e-foldів до того, м', f'{r_end*exp(-60):.1e}', 'розд. 2: 1e-27')
line('r для phi^2 / межа BK18', f'{8/60/0.036:.1f}', 'розд. 3: майже вчетверо')

print('\n--- PBH і гало (розд. 10)')
for k in (1e6, 1e7, 1e11, 1e12, 1e13):
    line(f'k={k:.0e} 1/Мпк', f'M~{(k/1e6)**-2:.0e} Msun, f~{1.5e-15*k:.0e} Гц', '')
rho = OM*2.775e11*(H0/100)**2
for k in (2, 10, 100):
    line(f'маса гало для k={k} 1/Мпк', f'{4/3*pi*rho*(pi/k)**3:.0e} Msun', 'розд. 10: k~2-10')

print('\n--- BAO: D_V/r_d (розд. 1, табл. bao_data)')
# WiggleZ: arXiv:1401.0358 (r_s,fid=148.6); eBOSS QSO: arXiv:1705.06373 (r_d,fid=147.78)
pub = {0.44: (1716/148.6, 83/148.6), 0.60: (2221/148.6, 101/148.6),
       0.73: (2516/148.6, 86/148.6), 1.52: (3843/147.78, 147/147.78)}
book = {0.44: (11.55, .56), 0.60: (14.95, .68), 0.73: (16.93, .58), 1.52: (26.00, .99)}
for z in pub:
    line(f'z={z}: опубліковано', f'{pub[z][0]:.2f} +- {pub[z][1]:.2f}',
         f'книга: {book[z][0]} +- {book[z][1]}; LCDM: {d_v(z)/147.09:.2f}')
print('\nD_M і D_V поруч, z=0.295:',
      f'{d_c(0, .295)/147.09:.2f} і {d_v(.295)/147.09:.2f}')
