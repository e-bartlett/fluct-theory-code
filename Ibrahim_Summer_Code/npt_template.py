from openmm import *
from openmm.app import *
from openmm.unit import *
import time
from datetime import datetime
import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem
import argparse
import json
import pandas as pd
import openmm

def main(base_dir, config_file):
  config  = json.load(open(config_file))
  print(f"Running with config: {config}", flush=True)
  DT = config["DT"] * getattr(openmm.unit, config["TIME_UNITS"])
  TEMPEERATURE = config["TEMPERATURE"] * getattr(openmm.unit, config["TEMPERATURE_UNITS"])
  PRESSURE = config["PRESSURE"] * getattr(openmm.unit, config["PRESSURE_UNITS"])
  TOTAL_SIMULATION_STEPS = config["NPT_STEPS"]
  # generating pdb
  sequence = config["SEQUENCE"] if "SEQUENCE" in config else None

  if not os.path.exists(os.path.join(base_dir, "inputs", config["pdb_file_name"])):
    pdb_save_dir = f"{base_dir}/inputs/{sequence}.pdb"
    mol = Chem.MolFromSequence(sequence)
    num_conformers = 1  # Number of conformers to generate
    mol = Chem.AddHs(mol)
    AllChem.EmbedMultipleConfs(mol, numConfs=num_conformers)

    # Optionally, optimize conformers
    for conf_id in range(mol.GetNumConformers()):
        AllChem.MMFFOptimizeMolecule(mol, confId=conf_id)
    mol = Chem.RemoveAllHs(mol)
    Chem.MolToPDBFile(mol, pdb_save_dir, confId=0)  # Save the first conformer (confId=0)
  else:
     pdb_save_dir = f"{base_dir}/inputs/{config['pdb_file_name']}"

  current_datetime = datetime.now().strftime('%Y-%m-%d_%H:%M:%S')
  outputs_path = f"{base_dir}/openmm_outputs"
  sequence_path = os.path.join(outputs_path, sequence) if sequence else outputs_path
  os.makedirs(sequence_path, exist_ok=True)
  state_dict_output_file = f"{sequence_path}/{current_datetime}_state-dict.csv"
  pdbx = PDBFile(pdb_save_dir)
  forcefield = ForceField(*config["forcefields"])
  # System Configuration
  nonbondedMethod = PME
  nonbondedCutoff = 10.5 * angstrom
  constraints = HBonds
  rigidWater = True

  print(f"Saving to {state_dict_output_file}", flush=True)
  # Prepare the Simulation

  print('Building system...', flush=True)
  # platform = Platform.getPlatformByName('CPU')
  topology = pdbx.topology
  positions = pdbx.positions
  modeller = Modeller(topology, positions)
  modeller.addHydrogens(forcefield)
  # modeller.addSolvent(forcefield, model='tip3p', numAdded=342)
  topology = modeller.getTopology()
  positions = modeller.getPositions()

  system = forcefield.createSystem(topology, nonbondedMethod=nonbondedMethod, nonbondedCutoff=nonbondedCutoff,
      constraints=constraints, rigidWater=rigidWater)
  system.addForce(MonteCarloBarostat(PRESSURE, TEMPEERATURE))
  integrator = NoseHooverIntegrator(TEMPEERATURE, 1/(200 * femtoseconds), DT)
  simulation = Simulation(topology, system, integrator)
  simulation.context.setPositions(positions)
  simulation.reporters.append(StateDataReporter(state_dict_output_file, 500, step=True,temperature=True, volume=True))


  context = simulation.context
  platform = context.getPlatform()
  platform_name = platform.getName()
  print(f"The simulation is running on the {platform_name} platform.", flush=True)


  if "debug" in config and config["debug"] == "True":
    state = simulation.context.getState(getPositions=True)
    positions = state.getPositions()

    # print(positions[676])
    state = simulation.context.getState(getForces=True)
    forces = np.linalg.norm(state.getForces(asNumpy = True), axis = 1)

    idx = np.argmax(forces)
    print(f"The max force is at {idx} and is {forces[idx]}")
    print(f"The average force is {np.mean(forces)}")
    print(f"The positions at {idx} are {positions[idx]}")
    print(f"The forces are: ")
    print(forces)

  # Minimize and Equilibrate
  print('Performing energy minimization...', flush=True)

  simulation.minimizeEnergy()
  # Simulate
  # simulation.reporters.append(xtcReporter)
  simulation.currentStep = 0
  for i in range(1000):
    print(f'Simulating {i}/{1000} picoseconds', flush=True)
    start_time = time.time()
    simulation.step(int(TOTAL_SIMULATION_STEPS/1000))
    end_time = time.time()
    simulation_time = end_time - start_time
    print(f"{int(TOTAL_SIMULATION_STEPS/1000)} Simulation Steps took {simulation_time} seconds to complete", flush=True)
    # simulation.saveState(f"{checkpoints_dir}/checkpoint_{i}")


  npt_data = pd.read_csv(state_dict_output_file)
  average_volume = npt_data["Box Volume (nm^3)"][int(1000//50):].mean() # everything but the first 1000 timesteps dumping every 50
  # average_volume = npt_data["Box Volume (nm^3)"].mean() #
  L = average_volume ** (1/3)
  print(f"Average volume after equilibation: {average_volume:.8f} nm^3", flush=True)
  positions = simulation.context.getState(getPositions=True).getPositions()
  simulation.topology.setPeriodicBoxVectors([Vec3(L, 0, 0),
                                             Vec3(0, L, 0),
                                             Vec3(0, 0, L)])

  with open(f'{base_dir}/inputs/{sequence}_complete.pdb', 'w') as f:
    PDBFile.writeFile(simulation.topology, positions, f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run OpenMM simulation for a given sequence.")
    parser.add_argument("base_dir", help="Base directory for output files.")
    parser.add_argument("config_file", help="Path to the configuration file.")
    args = parser.parse_args()
    main(args.base_dir, args.config_file)

