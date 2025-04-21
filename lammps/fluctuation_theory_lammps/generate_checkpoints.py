import argparse
import json
import os
from string import Template
from pathlib import Path
from importlib import resources as impresources
from fluctuation_theory_lammps import slurm_script_templates
from fluctuation_theory_lammps import slurm_script_headers

class RestartGenerator:
  def __init__(self, lammps_file, config_file):
    self.lammps_file = lammps_file
    self.config_file = config_file
    self.config = json.load(open(config_file, "r"))
    self.num_restarts = self.config["num_restarts"]
    self.restart_dir = "checkpoints"
    self.num_steps = int(self.config["num_steps"])
    self.job_name = self.config["job_name"]
    self.slurm_script_template = "nvt_template.sh"
    self.slurm_script_headers = self.config["nvt_headers_file"] if "nvt_headers_file" in self.config else impresources.files(slurm_script_headers) / "nvt_headers.sh"
    self.interval = int(self.num_steps/self.num_restarts)
    os.makedirs(self.restart_dir, exist_ok=True)
    os.chdir(Path(self.lammps_file).parent)
  def generate(self):
    with open(self.lammps_file, "r") as lammps_file, open("in_modified.nvt", "w") as out_file:
      out_file.write('log logs/log_lammps_nvt.log')
      lammps_lines = lammps_file.readlines()
      equilibration_ran = False
      for line in lammps_lines:
        if "run" not in line or equilibration_ran is False:
          out_file.write(line)
          if "run" in line:
            equilibration_ran = True
        else:
          out_file.write(f"restart {self.interval} {os.path.join(self.restart_dir, 'checkpoint_*')}\n")
          out_file.write("reset_timestep 0\n")
          out_file.write(f"run {self.num_steps}\n")
  def prepare_substitutions(self):
    with open(self.slurm_script_headers, "r") as f:
      headers = f.read()
    self.substitutions = {
      "headers": headers,
      "job_name": self.job_name,
      "config_file": self.config_file,
      "lammps_file": self.lammps_file
    }
  def generate_slurm_script(self):
    inp_file = impresources.files(slurm_script_templates) / self.slurm_script_template
    with inp_file.open("rt") as f:
        template = f.read()
    template = Template(template)
    slurm_script = template.substitute(self.substitutions)
    # we subsitute twice becuase the headers also have variables
    slurm_script  = Template(slurm_script)
    slurm_script = slurm_script.substitute(self.substitutions) 
    self.slurm_file_name = f"{self.job_name}_nvt.sh"
    with open(self.slurm_file_name, "w") as file:
      file.write(slurm_script)
  def submit_job(self):
    self.prepare_substitutions()
    self.generate_slurm_script()
    job_id = os.popen(f"sbatch {self.slurm_file_name} | awk '{{print $4}}'").read().strip()
    print(f"The NVT log is in {os.path.join(os.getcwd(), 'logs')}_nvt_{job_id}.out")
    print(f"The resarts are being generated in {os.path.join(os.getcwd(), self.restart_dir)}")

def main():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  args = argparser.parse_args()
  RestartGenerator(args.lammps_file, args.config_file).submit_job()
  
      
