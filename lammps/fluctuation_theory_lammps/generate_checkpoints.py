import argparse
from lammps import PyLammps
import json
import os
from pathlib import Path
def main():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the config file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  args = argparser.parse_args()
  config = json.load(open(args.config_file, "r"))
  num_restarts = config["num_restarts"]
  restart_dir = config["restarts_dir"]
  num_steps = config["num_steps"]
  os.makedirs(restart_dir, exist_ok=True)
  os.chdir(Path(args.lammps_file).parent)
  with open(args.lammps_file, "r") as lammps_file:
    L = PyLammps()
    lammps_lines = lammps_file.readlines()
    equilibration_ran = False
    for line in lammps_lines:
      if "run" not in line or equilibration_ran is False:
        L.command(line)
        if "run" in line:
          equilibration_ran = True
      else:
        L.restart(int(num_steps/num_restarts), os.path.join(restart_dir, "checkpoint_*"))
        L.reset_timestep(0)
        L.run(num_steps)
      
