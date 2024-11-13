import argparse
from lammps import PyLammps
import json
import os
from string import Template
from pathlib import Path
from importlib import resources as impresources
from fluctuation_theory_lammps import slurm_script_templates
class NVERunner:
  def __init__(self, lammps_file, config_file, job_id = None):
    self.lammps_file = lammps_file
    self.config_file = config_file
    self.config = json.load(open(config_file, "r"))
    self.num_restarts = self.config["num_restarts"]
    self.restart_dir = self.config["restarts_dir"]
    self.num_nve_steps = self.config["num_nve_steps"]
    self.job_name = self.config["job_name"]
    self.trajs_dir = self.config["trajs_dir"]
    self.restart_interval = self.config["num_steps"] // self.config["num_restarts"]
    self.dump_frequency = self.config["dump_frequency"]
    self.job_id = job_id
    os.makedirs(self.trajs_dir, exist_ok=True)
    os.makedirs("logs", exist_ok=True)
  def run_nve(self):
    with open(self.lammps_file, "r") as lammps_file:
      L = PyLammps()
      L.log(os.path.join("logs", f"lammps_log_{self.job_id}"))
      L.read_restart(os.path.join(self.restart_dir, f"checkpoint_{self.job_id * self.restart_interval}"))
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
    L.dump("traj", "all", "xtc", self.dump_frequency, os.path.join(self.trajs_dir, f"traj_{self.job_id}.xtc"))
    L.dump_modify("traj", "unwrap", "yes")
    # L.dump_modify("traj", "element", *config["element_names"])
    L.run(self.num_nve_steps)    
  def prepare_substitutions(self):    
    self.substitutions = {
      "job_name": self.job_name,
      "config_file": self.config_file,
      "lammps_file": self.lammps_file,
      "num_restarts": self.num_restarts
    }
  def generate_slurm_script(self):
    inp_file = impresources.files(slurm_script_templates) / "run_nve.sh"
    with inp_file.open("rt") as f:
        template = f.read()
    template = Template(template)
    slurm_script = template.substitute(self.substitutions)
    self.slurm_file_name = f"{self.job_name}_nve.sh"
    with open(self.slurm_file_name, "w") as file:
      file.write(slurm_script)
  def submit_job(self):
    self.prepare_substitutions()
    self.generate_slurm_script()
    os.system(f"sbatch {self.slurm_file_name}")

def main():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  args = argparser.parse_args()
  NVERunner(args.lammps_file, args.config_file).submit_job()
  
      
