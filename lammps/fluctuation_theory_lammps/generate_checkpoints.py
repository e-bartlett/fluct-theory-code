import argparse
from lammps import PyLammps
import json
import os
from string import Template
from pathlib import Path
from importlib import resources as impresources
from . import slurm_script_templates
from . import slurm_script_headers

class RestartGenerator:
  def __init__(self, lammps_file, config_file):
    self.lammps_file = lammps_file
    self.config_file = config_file
    self.config = json.load(open(config_file, "r"))
    self.num_restarts = self.config["num_restarts"]
    self.restart_dir = self.config["restarts_dir"]
    self.num_steps = self.config["num_steps"]
    self.job_name = self.config["job_name"]
    self.slurm_script_template = "nvt_template.sh"
    self.interval = int(self.num_steps/self.num_restarts)
    os.makedirs(self.restart_dir, exist_ok=True)
    os.chdir(Path(self.lammps_file).parent)
  def generate(self):
    with open(self.lammps_file, "r") as lammps_file:
      L = PyLammps()
      lammps_lines = lammps_file.readlines()
      equilibration_ran = False
      for line in lammps_lines:
        if "run" not in line or equilibration_ran is False:
          L.command(line)
          if "run" in line:
            equilibration_ran = True
        else:
          L.restart(self.interval, os.path.join(self.restart_dir, "checkpoint_*"))
          L.reset_timestep(0)
          L.run(self.num_steps)
  def prepare_substitutions(self):    
    self.substitutions = {
      "job_name": self.job_name,
      "config_file": self.config_file,
      "lammps_file": self.lammps_file
    }
  def generate_slurm_script(self):
    headers = impresources.files(slurm_script_headers) / "nvt_headers.sh"
    nvt_template = impresources.files(slurm_script_templates) / self.slurm_script_template
    with headers.open("rt") as f:
      header = f.read()
    with nvt_template.open("rt") as f:
        template = f.read()
    template = Template(header + "\n" + template)
    slurm_script = template.substitute(self.substitutions)
    self.slurm_file_name = f"{self.job_name}_nvt.sh"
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
  RestartGenerator(args.lammps_file, args.config_file).submit_job()
  
      
