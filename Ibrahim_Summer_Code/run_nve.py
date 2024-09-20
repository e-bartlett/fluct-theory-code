import os
from string import Template
import argparse
import json

def main(config_file, hold, num_jobs_per_script):
  with open("/home/i007s230/scratch/summer2024/optimizing_nve_workflow/nve_traj_jobs_template.sh", "r") as file:
    template = Template(file.read())
  
  config = json.load(open(config_file, "r"))

  sequence = config["SEQUENCE"] if "SEQUENCE" in config else ""
  os.makedirs(os.path.join("logs", f"nve_{sequence}_logs"), exist_ok=True)
  log_dir = f"logs/nve_{sequence}_logs/log"
  basedir = os.getcwd()
  pdb_file = f"{basedir}/inputs/{sequence}_complete.pdb" if sequence else f"{basedir}/inputs/{config["pdb_file_name"]}"

  substitutions = {
    "base_dir": basedir,
    "log_dir": log_dir,
    "sequence": sequence,
    "config_file": config_file, 
    "last_job_number": int(config["NUMCHECKPOINTS"]/num_jobs_per_script) - 1,
    "checkpoints_folder": config["checkpoints_dir"],
    "traj_save_dir": f"{basedir}/openmm_outputs/nve_trajs",
    "energy_ouput_dir": f"{basedir}/openmm_outputs/energy_from_checkpoints",
    "water_out_file": f"{basedir}/openmm_outputs/water_out.pdb",
    "pdb_file": pdb_file,
    "num_jobs_per_script": num_jobs_per_script,
  }

  slurm_script = template.safe_substitute(substitutions)
  with open(f"slurm_scripts/nve_{sequence}.sh", "w") as file:
    file.write(slurm_script)
  
  if not hold:
    os.system(f"sbatch slurm_scripts/nve_{sequence}.sh")


if __name__ == "__main__":
  parser = argparse.ArgumentParser()
  parser.add_argument("config_file", help="Path to the config file")
  parser.add_argument("--hold", help="Don't run the slurm script generated", type = bool, default = False)
  parser.add_argument("num_jobs_per_script", help="Number of jobs to run per script", type = int)
  args = parser.parse_args()
  config_file = args.config_file
  hold = args.hold
  num_jobs_per_script = args.num_jobs_per_script
  main(config_file, hold, num_jobs_per_script)

