import os
from string import Template
import argparse
import json

def main(config_file):
  with open("/home/i007s230/scratch/summer2024/optimizing_nve_workflow/nvt_template.sh", "r") as file:
    template = Template(file.read())
  
  config = json.load(open(config_file, "r"))

  sequence = config["SEQUENCE"] if "SEQUENCE" in config else ""
  logfile = os.path.join("logs", f"nvt_{sequence}.log")
  basedir = os.getcwd()

  substitutions = {
    "base_dir": basedir,
    "logfile": logfile,
    "sequence": sequence,
    "config_file": config_file
  }

  slurm_script = template.substitute(substitutions)
  with open(f"slurm_scripts/nvt_{sequence}.sh", "w") as file:
    file.write(slurm_script)
  
  os.system(f"sbatch slurm_scripts/nvt_{sequence}.sh")


if __name__ == "__main__":
  parser = argparse.ArgumentParser()
  parser.add_argument("config_file", help="Path to the config file")
  args = parser.parse_args()
  config_file = args.config_file
  main(config_file)

