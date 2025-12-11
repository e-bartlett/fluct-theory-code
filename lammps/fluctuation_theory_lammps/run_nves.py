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
  
  def write_log_headers(self, out, lj_out, task_id):
      out.write(f"log logs/lammps_log_{task_id}\n")
      lj_out.write(f"log logs/lj_energy_log_{task_id}\n")


  def process_initial_lines(self, lines, out, lj_out, restart_path):
    """
    Copy everything until the NVT fix or a 'run' command.
    Convert read_data -> read_restart.
    Skip velocity and thermo_style commands.
    Replace Coulombic pair_style with LJ-only in lj_out.
    """
    commands_to_skip = ("velocity", "thermo_style")
    num_fixes = 0

    for line in lines:
        stripped = line.strip()

        # stop before NVT
        if stripped.startswith("fix") and "nvt" in stripped:
            break

        # stop before original run
        if re.match(r"run\s+\d+", stripped):
            break

        # handle read_data -> read_restart
        if stripped.startswith("read_data"):
            out.write(f"read_restart {restart_path}\n")
            lj_out.write(f"{stripped}\n")
            continue

        # skip skip-list
        if stripped.startswith(commands_to_skip):
            continue

        # handle kspace_style
        if stripped.startswith("kspace_style"):
            # normal output keeps original
            out.write(line)
            # LJ-only version disables KSpace
            lj_out.write("kspace_style none\n")
            continue

        # count other fixes
        if stripped.startswith("fix"):
            num_fixes += 1
            out.write(line)
            lj_out.write(line)
            continue

        # pair_style handling
        if stripped.startswith("pair_style"):
            # normal output keeps original
            out.write(line)
            # LJ-only output: remove Coulomb if present
            # Replace any Coulombic style with lj/cut
            if "coul" in stripped:
                # preserve cutoff if specified
                tokens = stripped.split()
                if len(tokens) >= 2:
                    cutoff = tokens[-1] if tokens[-1].replace(".", "", 1).isdigit() else "10.5"
                else:
                    cutoff = "10.5"
                lj_out.write(f"pair_style lj/cut {cutoff}\n")
            else:
                lj_out.write(line)
            continue

        # normal line copy
        out.write(line)
        lj_out.write(line)

    return num_fixes


  def write_groups(self, groups, out, lj_out):
      """Write LAMMPS group commands."""
      if not groups:
          return
      for gname, gids in groups.items():
          line = f"group {gname} type {' '.join(str(x) for x in gids)}\n"
          out.write(line)
          lj_out.write(line)


  def write_compute_potentials(self, groups, out, lj_out):
      """group/group potentials for all pairs with replacement."""
      for g1, g2 in combinations_with_replacement(groups.keys(), 2):
          cname = f"{g1}_{g2}_pe"
          out.write(f"compute {cname} {g1} group/group {g2} kspace yes\n")

          # LJ version strips kspace
          lj_line = f"compute {cname} {g1} group/group {g2}\n"
          lj_out.write(lj_line)


  def write_compute_kinetic(self, groups, out):
      """Write per-group KE computes."""
      for g in groups:
          out.write(f"compute {g}_ke {g} ke\n")


  def build_thermo_styles(self, groups):
      base = "custom step time temp etotal ke pe evdwl ecoul elong ebond eangle edihed eimp"
      lj_base = "custom step time temp etotal ke pe evdwl"

      # group KE terms
      for g in groups:
          base += f" c_{g}_ke"

      # group/group PE terms
      for g1, g2 in combinations_with_replacement(groups, 2):
          base += f" c_{g1}_{g2}_pe"
          lj_base += f" c_{g1}_{g2}_pe"

      return base, lj_base


  def write_thermo(self, out, lj_out, thermo, thermo_lj):
      out.write(f"thermo_style {thermo}\n")
      lj_out.write(f"thermo_style {thermo_lj}\n")
      out.write("thermo_modify lost warn\n")
      lj_out.write("thermo_modify lost warn\n")


  def write_dumps_and_run(self, out, lj_out, task_id, dump_freq, nsteps):
      out.write(f"dump traj all xyz {dump_freq} trajs/traj_{task_id}.xyz\n")
      out.write(f"dump df all custom 5 dump_{task_id}.atom id type xu yu zu\n")
      out.write(f"run {nsteps}\n")
      lj_out.write(f"rerun       dump_{task_id}.atom dump x y z\n")


  def run_nve(self):
    os.makedirs("nve_lammps_inputs", exist_ok=True)

    # Load original LAMMPS file
    with open(self.lammps_file) as f:
        lines = f.readlines()

    restart_path = os.path.join(
        self.restart_dir,
        f"checkpoint_{self.task_id * self.restart_interval}"
    )

    out_path = f"nve_lammps_inputs/in_modified_{self.task_id}.nve"
    lj_path = f"nve_lammps_inputs/in_modified_{self.task_id}_lj.nve"

    with open(out_path, "w") as out, open(lj_path, "w") as lj_out:

        # headers
        self.write_log_headers(out, lj_out, self.task_id)

        # first pass through file
        num_fixes = self.process_initial_lines(lines, out, lj_out, restart_path)

        # write user groups
        self.write_groups(self.groups, out, lj_out)

        # potential energies
        self.write_compute_potentials(self.groups, out, lj_out)
 
        # kinetic energies
        self.write_compute_kinetic(self.groups, out)

        # add NVE fix
        out.write(f"fix {num_fixes+1} all nve\n")
        lj_out.write(f"fix {num_fixes+1} all nve\n")

        # thermo
        thermo, thermo_lj = self.build_thermo_styles(self.groups)
        self.write_thermo(out, lj_out, thermo, thermo_lj)

        # finalize run commands
        self.write_dumps_and_run(out, lj_out, self.task_id, self.dump_frequency, self.num_nve_steps)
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
      "debug": self.debug,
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