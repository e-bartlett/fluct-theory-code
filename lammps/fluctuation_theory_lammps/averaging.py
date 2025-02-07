import argparse
import json
import numpy as np
import os
from importlib import resources as impresources
from fluctuation_theory_lammps import slurm_script_templates
from string import Template


class Averager:
  def __init__(self, config_file):
    self.config_file = config_file
    self.config = json.load(open(config_file, "r"))
    self.num_restarts = self.config["num_restarts"]
    self.slurm_script_template = "nvt_template.sh"
    self.properties = self.config["properties"]
    self.job_name = f"{self.config['job_name']}_averaging"
    os.makedirs("property_derivatives", exist_ok=True)
  def get_temperature_derivative(self):    
    energies = np.empty(self.num_restarts, np.float32)
    for i in range(1, self.num_restarts + 1):
      with open(f"energies/energy_{i}.txt", "r") as f:
        energies[i - 1] = float(next(f))
    energies = energies.reshape(-1, 1)
    delta_E = energies - np.mean(energies)
    for property in self.properties:
      with open(f"{property}/1.csv", "r") as f:
        number_property_steps = 0
        index = []
        for line in f:
          number_property_steps += 1
          index.append(int(line.split(",")[0]))

      property_data = np.empty((self.num_restarts, number_property_steps), np.float32)
      for i in range(1, self.num_restarts + 1):
        ith_property = np.loadtxt(f"{property}/{i}.csv", delimiter=",")

        property_data[i - 1, :] = np.pad(ith_property[:, 1], (0, number_property_steps - ith_property.shape[0]), constant_values=np.nan)
      
      energy_scaled_property = property_data * delta_E
      temperature_derivative = np.mean(energy_scaled_property, axis=0)
      output_array = np.stack([np.array(index), temperature_derivative], axis=1)
      np.savetxt(os.path.join("property_derivatives", f"{property}_derivative.csv"), output_array, delimiter=", ", fmt="%f")
  def check_for_property_files(self):
    for property in self.properties:
      for i in range(1, self.num_restarts + 1):
        if not os.path.exists(f"{property}/{i}.csv"):
          raise FileNotFoundError(f"Property file {property}/{i}.csv does not exist. Check that logs from the nve step to make sure the property was computed.")
  def prepare_substitutions(self):    
    self.substitutions = {
      "job_name": self.job_name,
      "config_file": self.config_file,
    }
  def generate_slurm_script(self):
    inp_file = impresources.files(slurm_script_templates) / "average.sh"
    with inp_file.open("rt") as f:
        template = f.read()
    template = Template(template)
    slurm_script = template.substitute(self.substitutions)
    self.slurm_file_name = f"{self.job_name}_nve.sh"
    with open(self.slurm_file_name, "w") as file:
      file.write(slurm_script)
  def submit_job(self):
    self.check_for_property_files()
    self.prepare_substitutions()
    self.generate_slurm_script()
    os.system(f"sbatch {self.slurm_file_name}")
def main():
  argparser = argparse.ArgumentParser()
  argparser.add_argument("config_file", type=str, help='path to the config file')
  args = argparser.parse_args()
  Averager(args.config_file).submit_job()
  
      
