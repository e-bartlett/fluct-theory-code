import MDAnalysis as mda
import json
import argparse
import numpy as np
import numba

@numba.njit()
def find_average_msd_for_timestep(position_0, position_current):
  displacement = position_current - position_0
  return np.mean(np.sum(np.square(displacement), axis=1))
def write_msds_to_file(file, dump_freq, output_file):
  t0_positions = file.trajectory[0].positions.copy()
  with open(output_file, "w") as f:
    for i, t_current in enumerate(file.trajectory):
      avg_msd = find_average_msd_for_timestep(t0_positions, t_current.positions)
      time_step = i * dump_freq
      f.write(f"{time_step}, {avg_msd}\n")

def main(input_file, config_file, output_file):
  file = mda.coordinates.XYZ.XYZReader(input_file)
  paramaters = json.load(open(config_file))
  dump_freq = paramaters["dump_frequency"]
  write_msds_to_file(file, dump_freq, output_file)


if __name__ == "__main__":
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  argparser.add_argument("output_file", type=str, help='path to the output file')
  args = argparser.parse_args()
  main(args.lammps_file, args.config_file, args.output_file)