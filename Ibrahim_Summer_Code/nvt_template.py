from openmm import *
from openmm.app import *
from openmm.unit import *
import time
from datetime import datetime
import numpy as np
import os
import json
import argparse


def main(base_dir, config_file, seed):
  config  = json.load(open(config_file))
  DUMP_FREQUENCY = int(config["NVT_DUMP_FREQUENCY"])
  DT = config["DT"] * eval(config["TIME_UNITS"])
  TEMPEERATURE = config["TEMPERATURE"] * eval(config["TEMPERATURE_UNITS"])
  TOTAL_SIMULATION_STEPS = int(config["NVT_STEPS"])
  NUMCHECKPOINTS = int(config["NUMCHECKPOINTS"])
  EQUILIBRIUM_STEPS = int(config["NVT_EQUILIBRATION_STEPS"])
  sequence = config["SEQUENCE"] if "SEQUENCE" in config else None
  current_datetime = datetime.now().strftime('%Y-%m-%d_%H:%M:%S')
  output_path = f"{base_dir}/openmm_outputs/{sequence}" if  sequence else f"{base_dir}/openmm_outputs"
  output_file_name = f"{output_path}/seed_{seed}_traj.xtc"
  checkpoints_dir = f"{output_path}/seed_{seed}_checkpoints"
  inputs_dir = f"{base_dir}/inputs"
  pdb_save_dir = f"{inputs_dir}/{sequence}_complete.pdb" if sequence else f"{inputs_dir}/{config["pdb_file_name"]}"
  os.mkdir(checkpoints_dir)
  pdbx = PDBFile(pdb_save_dir)
  forcefield = ForceField(*config["forcefields"])
  # System Configuration

  nonbondedMethod = PME
  nonbondedCutoff = 10.5 * angstrom
  constraints = HBonds
  rigidWater = True

  print(f"Saving to {output_file_name}", flush=True)
  xtcReporter = XTCReporter(output_file_name, DUMP_FREQUENCY, enforcePeriodicBox=False)
  # Prepare the Simulation

  print('Building system...', flush=True)
  # platform = Platform.getPlatformByName('CPU')
  topology = pdbx.topology
  positions = pdbx.positions
  # modeller = Modeller(topology, positions)
  # modeller.addHydrogens(forcefield)
  # modeller.addSolvent(forcefield, model='tip3p', numAdded=342)
  # topology = modeller.getTopology()
  # positions = modeller.getPositions()
  system = forcefield.createSystem(topology, nonbondedMethod=nonbondedMethod, nonbondedCutoff=nonbondedCutoff,
      constraints=constraints, rigidWater=rigidWater)
  integrator = NoseHooverIntegrator(TEMPEERATURE, 1/(200 * femtoseconds), DT)
  simulation = Simulation(topology, system, integrator)
  # simulation.loadState(npt_positions)
  simulation.context.setPositions(positions)


  # with open(f'{inputs_dir}/{sequence}_complete.pdb', 'w') as f:
  #     PDBFile.writeFile(topology, positions, f)
  # for i in range(simulation.system.getNumForces()):
  #     print(simulation.system.getForce(i))
  start_time = time.time()
  simulation.minimizeEnergy()

  print('Equilibrating...', flush=True)
  simulation.context.setVelocitiesToTemperature(TEMPEERATURE, seed)
  simulation.step(EQUILIBRIUM_STEPS)
  end_time = time.time()

  equilibration_time = end_time - start_time

  print(f"{EQUILIBRIUM_STEPS} Equilibration Steps took {equilibration_time} seconds to complete", flush=True)
  # Simulate
  simulation.reporters.append(xtcReporter)
  simulation.currentStep = 0
  for i in range(NUMCHECKPOINTS):
    print(f'Simulating {i}/{NUMCHECKPOINTS} picoseconds', flush=True)
    start_time = time.time()
    simulation.step(int(TOTAL_SIMULATION_STEPS/NUMCHECKPOINTS))
    end_time = time.time()
    simulation_time = end_time - start_time
    print(f"{int(TOTAL_SIMULATION_STEPS/NUMCHECKPOINTS)} Simulation Steps took {simulation_time} seconds to complete", flush=True)
    simulation.saveState(f"{checkpoints_dir}/checkpoint_{i}")



  config["checkpoints_dir"] = checkpoints_dir
  with open(config_file, "w") as json_file:
     json.dump(config, json_file)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('base_dir', type=str, help='Base directory')
    parser.add_argument('config_file', type=str, help='Path to config file')
    parser.add_argument('--seed', type=int, default=0, help='Random seed')
    args = parser.parse_args()

    main(args.base_dir, args.config_file, args.seed)
