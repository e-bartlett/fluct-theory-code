import argparse
import json
import os
from string import Template
from pathlib import Path
from importlib import resources as impresources
from fluctuation_theory_lammps import slurm_script_templates
from fluctuation_theory_lammps import slurm_script_headers
from itertools import combinations_with_replacement
import re
LJ_STYLES = {
              "lj/cut",
              "lj/cut/coul/cut",
              "lj/cut/coul/long",
              "lj/cut/coul/debye",
              "lj/long/coul/long",
              "lj/smooth",
              "lj/smooth/linear",
          }
class NVERunner:
  
  def __init__(self, lammps_file, config_file, task_id = None, header_file = None, hold = False, debug = False):
    self.debug = False
    self.lammps_file = lammps_file
    self.config_file = config_file
    self.config = json.load(open(config_file, "r"))
    self.num_restarts = int(self.config["num_restarts"]) if not debug else 1
    self.restart_dir = self.config["restarts_dir"]
    self.num_nve_steps = int(self.config["num_nve_steps"]) if not debug else 20
    self.job_name = self.config["job_name"]
    self.restart_interval = int(self.config["num_steps"] // self.config["num_restarts"])
    self.dump_frequency = int(self.config["dump_frequency"])
    self.task_id = task_id
    self.properties = [f"{prop}_outputs" for prop in self.config["properties"]]
    self.compute_properties_commands = self.config["compute_properties_commands"]
    self.headers_file = header_file if ((header_file is not None) and os.path.exists(header_file)) else impresources.files(slurm_script_headers) / "nve_headers.sh"
    self.hold = hold
    self.groups = self.config.get("groups", {})
    os.makedirs("trajs", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    os.makedirs("energies", exist_ok=True)
    for property in self.properties:
      os.makedirs(os.path.join(property), exist_ok=True)
    self.compute_property_lines = "\n".join(
      [command + r" trajs/traj_${SLURM_ARRAY_TASK_ID}.xyz config.json " + property + r"/${SLURM_ARRAY_TASK_ID}.dat"  
      for command, property in zip(self.compute_properties_commands, self.properties)])
    if not self.are_checkpoints_completed() and not debug:
      print("Not all checkpoints have been completed. Make sure that the getLammpsrestarts command has finished before running this command")
      exit(1)
  
  def are_checkpoints_completed(self):
    return os.path.isdir(self.restart_dir) and len(os.listdir(os.path.join(self.restart_dir))) == self.num_restarts
  
  def get_lj_cut_from_lammps(self, fname):
      with open(fname) as f:
          lines = f.readlines()

      for line in lines:
          # remove comments + trim
          line = line.split('#')[0].strip()
          if not line:
              continue

          # match pair_style
          m = re.match(r"pair_style\s+(.+)", line)
          if not m:
              continue

          tokens = m.group(1).split()
          style = tokens[0]

          # common LJ styles that include a Lennard-Jones cutoff

          if style in LJ_STYLES:
              # LJ style: cutoff is the last numeric token
              nums = [float(t) for t in tokens[1:] if re.fullmatch(r"[0-9]*\.?[0-9]+", t)]
              if nums:
                  return nums[-1]
              else:
                  return None

      return None

  def run_nve(self):
    os.makedirs("nve_lammps_inputs", exist_ok=True)
    lj_cut = self.get_lj_cut_from_lammps(self.lammps_file)
    with open(self.lammps_file, "r") as lammps_file, open(f"nve_lammps_inputs/in_modified_{self.task_id}.nve", "w") as out_file, open(f"nve_lammps_inputs/in_modified_{self.task_id}_lj.nve", "w") as lj_energy_file:
      out_file.write(f'log {os.path.join("logs", f"lammps_log_{self.task_id}")}\n')
      lj_energy_file.write(f'log {os.path.join("logs", f"lj_energy_log_{self.task_id}")}\n')
      restart_path = os.path.join(self.restart_dir, f"checkpoint_{self.task_id * self.restart_interval}\n")
      lammps_lines = lammps_file.readlines()
      commands_to_skip = ["read_data", "velocity", "thermo_style"]
      num_fixes = 0
      for line in lammps_lines:
        if line.startswith("fix") and "nvt" in line:
          break
        elif line.startswith("fix"):
          num_fixes += 1
          out_file.write(line)
          lj_energy_file.write(line)
        elif line.startswith("read_data"):
          out_file.write(f'read_restart {restart_path}')
          lj_energy_file.write(f'read_restart {restart_path}')
        elif line.startswith(tuple(commands_to_skip)):
          continue
        elif len(re.findall(r"run\s+\d+", line)) > 0:
          break
        else:
          out_file.write(line)
          line = line.split('#')[0].strip()
          if not line:
              continue

          # match pair_style
          m = re.match(r"pair_style\s+(.+)", line)
          if not m:
              continue

          tokens = m.group(1).split()
          style = tokens[0]
          if style in LJ_STYLES:
            lj_energy_file.write(f"pair style lj/cut {lj_cut}\n")
          else:
            lj_energy_file.write(line)

    # add nve modifications
    # add group group computations
      if self.groups.keys():
        for group_name, group_ids in self.groups.items():
          out_file.write(f'group {group_name} type {" ".join([str(gid) for gid in group_ids])}\n')
          lj_energy_file.write(f'group {group_name} type {" ".join([str(gid) for gid in group_ids])}\n')
      # Potential energies
      for group1, group2 in combinations_with_replacement(self.groups.keys(), 2):
        # compute     ww      water   group/group     water   kspace yes
        compute_name = f"{group1}_{group2}_pe"
        compute_name_lj = f"{group1}_{group2}_pe"
        out_file.write(f'compute {compute_name} {group1} group/group {group2} kspace yes\n')
        lj_energy_file.write(f'compute {compute_name_lj} {group1} group/group {group2}\n')
      # Kinetic energies
      for group in self.groups.keys():
        compute_name = f"{group}_ke"
        out_file.write(f'compute {compute_name} {group} ke\n')
      # Total energies
      out_file.write(f"fix {num_fixes+1} all nve\n")
      thermo_style = "custom step time temp etotal ke pe evdwl ecoul elong ebond eangle edihed eimp"
      thermo_style_lj = "custom step time temp etotal ke pe evdwl ecoul elong ebond eangle edihed eimp"
      for group in self.groups.keys():
        thermo_style += f" c_{group}_ke"
      for group1, group2 in combinations_with_replacement(self.groups.keys(), 2):
        thermo_style += f" c_{group1}_{group2}_pe"
        thermo_style_lj += f" c_{group1}_{group2}_pe"
      out_file.write(f"thermo_style {thermo_style}\n")
      lj_energy_file.write(f"thermo_style {thermo_style_lj}\n")
      out_file.write("thermo_modify lost warn\n")
      lj_energy_file.write("thermo_modify lost warn\n")
      out_file.write(f'dump traj all xyz {self.dump_frequency} {os.path.join("trajs", f"traj_{self.task_id}.xyz")}\n')
      out_file.write(f"run {self.num_nve_steps}")
      lj_energy_file.write(f"run 1")
    # L.command("dump_modify traj unwrap yes")
  def prepare_substitutions(self):  
    with open(self.headers_file, "r") as f:
      headers = f.read()
    headers = Template(headers)
    headers = headers.substitute({"restart_list": f"1-{self.num_restarts}", "job_name": self.job_name})  
    self.substitutions = {
      "headers": headers,
      "job_name": self.job_name,
      "config_file": self.config_file,
      "lammps_file": self.lammps_file,
      "restart_list": f"1-{self.num_restarts}",
      "compute_properties_commands": self.compute_property_lines,
      "debug": self.debug
    }
  def missing_substitutions(self):
    missing_trajs = set()
    for property in self.properties:
      present_trajs = [int(traj.split(".")[0]) for traj in os.listdir(property)]
      missing_trajs = missing_trajs | (set(range(1, self.num_restarts + 1)) - set(present_trajs))

    present_energies = [int(file.split("_")[1].split(".")[0]) for file in os.listdir("energies")]
    missing_trajs = missing_trajs | (set(range(1, self.num_restarts + 1)) - set(present_energies))

    self.missing_trajs = list(missing_trajs)
    self.missing_trajs.sort()

    with open(self.headers_file, "r") as f:
      headers = f.read()
    headers = Template(headers)
    headers = headers.substitute({
      "restart_list": "[" + ",".join([str(traj_number) for traj_number in self.missing_trajs]) + "]",
      "job_name": self.job_name
    })  
    self.substitutions = {
      "headers": headers,
      "job_name": self.job_name,
      "config_file": self.config_file,
      "lammps_file": self.lammps_file,
      "compute_properties_commands": self.compute_property_lines,
    }

  def generate_slurm_script(self, file):
    inp_file = impresources.files(slurm_script_templates) / file
    with inp_file.open("rt") as f:
        template = f.read()
    template = Template(template)
    slurm_script = template.substitute(self.substitutions)
    self.slurm_file_name = f"{self.job_name}_nve.sh"
    with open(self.slurm_file_name, "w") as file:
      file.write(slurm_script)
  def submit_job(self):
    self.prepare_substitutions()
    self.generate_slurm_script("run_nve.sh")
    os.system(f"sbatch {self.slurm_file_name}") if not self.hold else print(f"The NVE job slurm script is generated at {self.slurm_file_name}")
    print(f"Energies will be stored in {os.path.join(os.getcwd(), 'energies')}")
    print(f"Trajectories will be stored in {os.path.join(os.getcwd(), 'trajs')}")
    for property in self.properties:
      print(f"Property {property} will be stored in {os.path.join(os.getcwd(), property)}")
  def rerun_analysis_job(self):
    self.prepare_substitutions()
    self.generate_slurm_script("rerun_analysis_template.sh")
    os.system(f"sbatch {self.slurm_file_name}") if not self.hold else print(f"The NVE job slurm script is generated at {self.slurm_file_name}")
    for property in self.properties:
      print(f"Property {property} will be stored in {os.path.join(os.getcwd(), property)}")
  def run_missing(self):
    self.missing_substitutions()
    self.generate_slurm_script("run_nve.sh")
    os.system(f"sbatch {self.slurm_file_name}") if not self.hold else print(f"The NVE job slurm script is generated at {self.slurm_file_name}")
    for property in self.properties:
      print(f"Property {property} will be stored in {os.path.join(os.getcwd(), property)}")
  def debug_analysis(self):
    # just run 1 short job to test if the analysis code is working 
    # the nve length must be set in the instance of this class that is launched from the slurm script
    self.num_restarts = 1
    self.debug = True
    self.prepare_substitutions()
    self.generate_slurm_script("run_nve.sh")
    os.system(f"sbatch {self.slurm_file_name}") if not self.hold else print(f"The NVE job slurm script is generated at {self.slurm_file_name}")
def main():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  argparser.add_argument("--header_file", type=str, help='path to the header file', default=None)
  argparser.add_argument("--hold", action="store_true", default=False)
  args = argparser.parse_args()
  NVERunner(args.lammps_file, args.config_file, task_id=None, header_file=args.header_file, hold=args.hold).submit_job()
  
def rerun_analysis():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  argparser.add_argument("--header_file", type=str, help='path to the header file', default=None)
  argparser.add_argument("--hold", action="store_true", default=False)
  args = argparser.parse_args()
  NVERunner(args.lammps_file, args.config_file, task_id=None, header_file=args.header_file, hold=args.hold).rerun_analysis_job()

def run_missing():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  argparser.add_argument("--header_file", type=str, help='path to the header file', default=None)
  argparser.add_argument("--hold", action="store_true", default=False)
  args = argparser.parse_args()
  NVERunner(args.lammps_file, args.config_file, task_id=None, header_file=args.header_file, hold=args.hold).run_missing()

def debug_analysis():
  argparser = argparse.ArgumentParser()
  argparser.add_argument('lammps_file', type=str, help='path to the lammps file')
  argparser.add_argument("config_file", type=str, help='path to the config file')
  argparser.add_argument("--header_file", type=str, help='path to the header file', default=None)
  argparser.add_argument("--hold", action="store_true", default=False)
  args = argparser.parse_args()
  NVERunner(args.lammps_file, args.config_file, task_id=None, header_file=args.header_file, hold=args.hold).debug_analysis()