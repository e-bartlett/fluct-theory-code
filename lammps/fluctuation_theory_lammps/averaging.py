import argparse
import json
import numpy as np
import os
from importlib import resources as impresources
from fluctuation_theory_lammps import slurm_script_templates
from fluctuation_theory_lammps import slurm_script_headers
from string import Template
import shutil
import random



class Averager:
  def __init__(self, config_file, calc_act = False, clean = False, compress = False, hold = False, header_file = None):
    self.config_file = config_file
    self.config = json.load(open(config_file, "r"))
    self.num_restarts = self.config["num_restarts"]
    self.slurm_script_template = "nvt_template.sh"
    self.properties = [f"{prop}_outputs" for prop in self.config["properties"]]
    self.job_name = f"{self.config['job_name']}_averaging"
    self.calc_act = calc_act
    self.clean = clean
    self.compress = compress
    self.headers_file = header_file if ((header_file is not None) and os.path.exists(header_file)) else impresources.files(slurm_script_headers) / "average_headers.sh"
    self.hold = hold
    if self.calc_act:
      os.makedirs("activation_energies", exist_ok=True)
    os.makedirs("property_derivatives", exist_ok=True)
    os.makedirs("average_properties", exist_ok=True)

    self.check_if_nve_completed()
  
  def check_if_nve_completed(self):
    for traj_number in random.sample(range(1, self.num_restarts + 1), int(self.num_restarts / 5)):
      traj_file = f"trajs/traj_{traj_number}.xyz"
      energy_file = os.path.join("energies", f"energy_{traj_number}.txt")
      if not os.path.isfile(traj_file):
        print (f"Trajectory {traj_file} does not exist. Make sure that the nve step has completed.")
        exit(1)
      if not os.path.isfile(energy_file):
        print (f"Energy file {energy_file} does not exist. Make sure that the nve step has completed.")
        exit(1)
      for property in self.properties:
        property_file = f"{property}/{traj_number}.dat"
        if not os.path.isfile(traj_file) or not os.path.isfile(property_file):
          print (f"Property {property_file} does not exist. Make sure that the nve step has completed.")
          exit(1)
  def get_temperature_derivative(self):    
    # energies = np.empty(self.num_restarts, np.float32)
    energies = []
    for i in range(1, self.num_restarts + 1):
      with open(f"energies/energy_{i}.txt", "r") as f:
        energies.append(json.load(f))
    energy_keys = list(energies[0].keys())
    energy_values = np.array([[energy[term] for term in energy_keys] for energy in energies]) # (num_restarts, num_energy_terms)
    energy_values = energy_values.reshape(-1, len(energy_keys)) # (num_restarts, num_energy_terms)
    delta_E = energy_values - np.mean(energy_values, axis=0) # (num_restarts, num_energy_terms)
    delta_E = delta_E[:, :, np.newaxis] # (num_restarts, num_energy_terms, 1)
    for property in self.properties:
      prop_1 = np.genfromtxt(f"{property}/1.dat")
      number_property_steps = prop_1.shape[0]
      index = prop_1[:, 0]
      property_data = np.empty((self.num_restarts, number_property_steps), np.float32) # (num_restarts, number_property_steps)
      for i in range(1, self.num_restarts + 1):
        ith_property = np.genfromtxt(f"{property}/{i}.dat")

        property_data[i - 1, :] = np.pad(ith_property[:, 1], (0, number_property_steps - ith_property.shape[0]), constant_values=np.nan)
      property_data = property_data[:, np.newaxis, :] # (num_restarts, 1, number_property_steps)
      energy_scaled_property = delta_E * property_data # (num_restarts, num_energy_terms, number_property_steps)
      temperature_derivative = np.mean(energy_scaled_property, axis=0) # (num_energy_terms, number_property_steps)
      index = np.array(index)
      for i, energy_key in enumerate(energy_keys):
        output_array = np.stack([index, temperature_derivative[i, :]], axis=1)
        np.savetxt(os.path.join("property_derivatives", f"{property}_derivative_{energy_key}.dat"), output_array, delimiter=" ", fmt="%f")
        average_property = np.stack([index, np.mean(property_data[:, 0, :], axis=0)], axis=1)
        np.savetxt(os.path.join("average_properties", f"{property}_average.dat"), average_property, delimiter=" ", fmt="%f")
        if self.calc_act and "msd" in property:
          avg_msd = average_property
          msd_derivative = output_array
          avg_msd_slope, _ = np.polyfit(avg_msd[:, 0], avg_msd[:, 1], 1)
          msd_derivative_slope, _ = np.polyfit(msd_derivative[:, 0], msd_derivative[:, 1], 1)
          os.makedirs("activation_energies", exist_ok=True)
          property_name = property.replace("msd", "diffusion")
          with open(f"activation_energies/total_activation_energy_{property_name}_{energy_key}.dat", "w") as f:
            f.write(f"{msd_derivative_slope / avg_msd_slope}\n")
    if self.clean:
      self.clean_up()
    if self.compress:
      os.system(f"tar -czvf {self.job_name}_trajs.tar.gz trajs")
      shutil.rmtree("trajs")
  def clean_up(self):
    shutil.rmtree("trajs")
    shutil.rmtree("energies")
    shutil.rmtree("checkpoints")
    shutil.rmtree("logs")
    os.remove("trajs.xyz")
    os.remove(f"{self.job_name})nvt.sh")
    os.remove(f"{self.job_name}_nve.sh")
    os.remove(f"{self.job_name}_averaging_nve.sh")
    for property in self.properties:
      shutil.rmtree(property)

  def check_for_property_files(self):
    for property in self.properties:
      for i in range(1, self.num_restarts + 1):
        if not os.path.exists(f"{property}/{i}.dat"):
          raise FileNotFoundError(f"Property file {property}/{i}.dat does not exist. Check that logs from the nve step to make sure the property was computed.")
  def prepare_substitutions(self):
    with open(self.headers_file, "r") as f:
      headers = f.read()
    headers = Template(headers)
    headers = headers.substitute({"job_name": self.job_name})  
    python_code = f"""
from fluctuation_theory_lammps.averaging import Averager
Averager("{self.config_file}", {self.calc_act}, {self.clean}, {self.compress}).get_temperature_derivative()"""    
    self.substitutions = {
      "headers": headers,
      "job_name": self.job_name,
      "python_code": python_code,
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
    os.system(f"sbatch {self.slurm_file_name}") if not self.hold else print(f"The NVE job slurm script is generated at {self.slurm_file_name}")
def main():
  argparser = argparse.ArgumentParser()
  argparser.add_argument("config_file", type=str, help='path to the config file')
  argparser.add_argument("--calc_act", action="store_true", default=False)
  argparser.add_argument("--clean", action="store_true", default=False)
  argparser.add_argument("--compress", action="store_true", default=False)
  argparser.add_argument("--hold", action="store_true", default=False)
  argparser.add_argument("--header_file", type=str, help='path to the header file', default=None)
  args = argparser.parse_args()
  Averager(args.config_file, args.calc_act, args.clean, args.compress, args.hold, args.header_file).submit_job()
  
      
if __name__ == "__main__":
  os.chdir("/home/i007s230/scratch/testing/bulk_water_example")
  Averager("config.json").get_temperature_derivative()