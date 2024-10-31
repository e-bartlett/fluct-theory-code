import argparse
from lammps import PyLammps
import json
import os
from pathlib import Path
def main():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  argparser.add_argument("restart_number", type=int, help='which restart file to run')
  args = argparser.parse_args()
  run_nves(args.lammps_file, args.config_file, args.restart_number)

def run_nves(lammps_file, config_file, restart_number):
  config = json.load(open(config_file, "r"))
  restart_dir = config["restarts_dir"]
  num_nve_steps = config["num_nve_steps"]
  restart_interval = config["num_steps"] / config["num_restarts"]
  dump_frequency = config["dump_frequency"]
  trajs_dir = config["trajs_dir"]
  with open(lammps_file, "r") as lammps_file:
    L = PyLammps()
    os.makedirs(trajs_dir, exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    L.log(os.path.join("logs", f"lammps_log_{restart_number}"))
    L.read_restart(os.path.join(restart_dir, f"checkpoint_{int(restart_number * restart_interval)}"))
    lammps_lines = lammps_file.readlines()
    commands_to_skip = ["units", "atom_style", "boundary", "read_data", "velocity", "fix"]
    for line in lammps_lines:
      if line.startswith(tuple(commands_to_skip)):
        continue
      if line.startswith("run"):
        break
      L.command(line)
    

    # add nve modifications
    L.fix(1, "all", "nve")
    L.thermo_modify("lost", "warn")
    L.dump("traj", "all", "xtc", dump_frequency, os.path.join(trajs_dir, f"traj_{restart_number}.xtc"))
    L.dump_modify("traj", "unwrap", "yes")
    # L.dump_modify("traj", "element", *config["element_names"])
    L.run(num_nve_steps)    