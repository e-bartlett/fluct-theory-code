# demo.py
from lammps import lammps, LMP_STYLE_GLOBAL, LMP_TYPE_SCALAR
lmp = lammps()
lmp.file("in.demo")
pe = lmp.get_thermo("pe")
print(f"Potential energy from extract_compute = {pe}")
ke = lmp.get_thermo("ke")
print(f"Kinetic energy from extract_variable = {ke}")