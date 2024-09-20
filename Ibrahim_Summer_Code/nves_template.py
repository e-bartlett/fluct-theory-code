import time
from openmm import *
from openmm.app import *
from openmm.unit import *
import time
from datetime import datetime
import os
import argparse
import json

nonbondedMethod = PME
nonbondedCutoff = 10.5 * angstrom
constraints = None
rigidWater = True

def nve_simulation(base_dir, config, checkpoint_file, output_filename):
  DUMP_FREQUENCY = config["NVE_DUMP_FREQUENCY"]
  DT = config["DT"] * eval(config["TIME_UNITS"])
  STEPS = config["NVE_STEPS"]
  sequence = config["SEQUENCE"] if "SEQUENCE" in config else None
  inputs_dir = f"{base_dir}/inputs"
  pdb_save_dir = f"{inputs_dir}/{sequence}_complete.pdb" if sequence else f"{inputs_dir}/{config['pdb_file_name']}"
  # Input Files
  print(f"Starting NVE simulation off of {checkpoint_file}", flush=True)
  pdbx = PDBFile(pdb_save_dir)
  forcefield = ForceField(*config["forcefields"])
  # System Configuration
  nonbondedMethod = PME
  nonbondedCutoff = 10.5 * angstrom
  constraints = HBonds
  rigidWater = True
  xtcReporter = XTCReporter(output_filename, DUMP_FREQUENCY, enforcePeriodicBox=False)

  # Prepare the Simulation
  # platform = Platform.getPlatformByName('CPU')
  topology = pdbx.topology
  system = forcefield.createSystem(topology, nonbondedMethod=nonbondedMethod, nonbondedCutoff=nonbondedCutoff,
      constraints=constraints, rigidWater=rigidWater)
  integrator = VerletIntegrator(DT)
  simulation = Simulation(topology, system, integrator)
  simulation.loadState(checkpoint_file)
  # Simulate
  start_time = time.time()
  simulation.reporters.append(xtcReporter)
  simulation.currentStep = 0
  simulation.step(STEPS)
  end_time = time.time()
  simulation_time = end_time - start_time

  print(f"An NVE simulation was run from {checkpoint_file} for {STEPS} steps it took {simulation_time}", flush=True)

def main(base_dir, config_file, save_dir, job_id):
  config = json.load(open(config_file))
  os.makedirs(save_dir, exist_ok=True)
  checkpoint_file = os.path.join(config["checkpoints_dir"], f"checkpoint_{job_id}")
  output_folder = os.path.join(save_dir, f"nve_traj_from_checkpoint_{job_id}.xtc")
  nve_simulation(base_dir, config, checkpoint_file, output_folder)


if __name__ == "__main__":
  parser = argparse.ArgumentParser()
  parser.add_argument("base_dir", type=str)
  parser.add_argument("config_file", type=str)
  parser.add_argument("--checkpoints_folder", type=str, required=True)
  parser.add_argument("--save_dir", type=str, required=True)
  parser.add_argument("--job_id", type=int, required=True)
  args = parser.parse_args()
  main(args.base_dir, args.config_file, args.save_dir, args.job_id)




