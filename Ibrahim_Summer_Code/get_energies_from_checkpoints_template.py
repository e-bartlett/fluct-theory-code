import multiprocessing
import time
from openmm import *
from openmm.app import *
from openmm.unit import *
import time
from datetime import datetime
import os
import argparse
import numpy as np
import pickle
import json

nonbondedMethod = PME
nonbondedCutoff = 10.5 * angstrom
constraints = None
rigidWater = True

def get_energies_from_checkpoint(pdbx, forcefield, checkpoint_file):
  # System Configuration
  system = forcefield.createSystem(pdbx.topology, nonbondedMethod=nonbondedMethod, nonbondedCutoff=nonbondedCutoff,
      constraints=constraints, rigidWater=rigidWater)

  for i, f in enumerate(system.getForces()):
      f.setForceGroup(i)

  # for force in system.getForces():
  #     if isinstance(force, NonbondedForce):
  #         force.setForceGroup(0)
  #         force.addGlobalParameter("coulomb_scale", 1)
  #         force.addGlobalParameter("lj_scale", 1)
  #         for i in range(force.getNumParticles()):
  #             charge, sigma, epsilon = force.getParticleParameters(i)
  #             force.setParticleParameters(i, 0, 0, 0)
  #             force.addParticleParameterOffset("coulomb_scale", i, charge, 0, 0)
  #             force.addParticleParameterOffset("lj_scale", i, 0, sigma, epsilon)
  #         # for i in range(force.getNumExceptions()):
  #         #   p1, p2, chargeProd, sigma, epsilon = force.getExceptionParameters(i)
  #         #   # print(f"p1 is {p1} and p2 is {p2} and the charge prod is {chargeProd}")
  #         #   # print(f"sigma is {sigma} and epsilon is {epsilon}")
  #         #   force.setExceptionParameters(i, p1, p2, 0, 0, 0)
  #     else:
  #         force.setForceGroup(1)

  integrator = VerletIntegrator(1*femtoseconds)
  simulation = Simulation(topology, system, integrator)
  simulation.loadState(checkpoint_file)
  energy_decomposition = {}

  for i, f in enumerate(system.getForces()):
      state = simulation.context.getState(getEnergy=True, groups={i})
      energy_decomposition[f.getName()] = state.getPotentialEnergy().value_in_unit(kilocalories_per_mole)

  

  # def energy(context, coulomb_scale, lj_scale):
  #   context.setParameter("coulomb_scale", coulomb_scale)
  #   context.setParameter("lj_scale", lj_scale)
  #   return context.getState(getEnergy=True, groups={0}).getPotentialEnergy()



  # print(f"Total energy: {energy(simulation.context, 1, 1).value_in_unit(kilocalorie_per_mole)}")
  # print(f"LJ energy: {energy(simulation.context, 0, 1).value_in_unit(kilocalorie_per_mole)}")
  # print(f"Coulomb energy: {energy(simulation.context, 1, 0).value_in_unit(kilocalorie_per_mole)}")
  LJ_energy = energy_decomposition["LennardJones"] + energy_decomposition["LennardJones14"] if "LennardJones14" in energy_decomposition else energy_decomposition["LennardJones"]
  coulombic_energy = energy_decomposition["NonbondedForce"]
  bond_energy = energy_decomposition["HarmonicBondForce"]
  angular_energy = energy_decomposition["HarmonicAngleForce"]
  dihedral_energy = energy_decomposition["PeriodicTorsionForce"] if "PeriodicTorsionForce" in energy_decomposition else 0
  kinetic_energy = simulation.context.getState(getEnergy=True).getKineticEnergy().value_in_unit(kilocalories_per_mole)
  total_energy = LJ_energy + coulombic_energy + bond_energy + angular_energy + dihedral_energy + kinetic_energy

  return LJ_energy, coulombic_energy, bond_energy, angular_energy, dihedral_energy, kinetic_energy, total_energy

def main(base_dir, config_file, checkpoint_file, outputfile):
  config = json.load(open(config_file))
  sequence = config["SEQUENCE"] if "SEQUENCE" in config else None
  inputs_dir = f"{base_dir}/inputs"
  pdb_save_dir = f"{inputs_dir}/{sequence}_complete.pdb" if sequence else f"{inputs_dir}/{config["pdb_file_name"]}"
  pdbx = PDBFile(pdb_save_dir)
  forcefield = ForceField(*config["forcefields"])
  LJ_energy, coulombic_energy, bond_energy, angular_energy, dihedral_energy, kinetic_energy, total_energy = get_energies_from_checkpoint(pdbx, forcefield, checkpoint_file)
  energies = {
    "LJ": LJ_energy,
    "coulombic": coulombic_energy,
    "bond": bond_energy,
    "angular": angular_energy,
    "dihedral": dihedral_energy,
    "kinetic": kinetic_energy,
    "total": total_energy
  }
  with open(outputfile, "wb") as f:
    pickle.dump(energies, f)


if __name__ == "__main__":
  parser = argparse.ArgumentParser()
  parser.add_argument("base_dir", type=str)
  parser.add_argument("config_file", type=str)
  parser.add_argument("checkpoint_file", type=str)
  parser.add_argument("outputfile", type=str)
  args = parser.parse_args()
  main(args.base_dir, args.config_file, args.checkpoint_file, args.outputfile)
# def main(checkpoints_folder, output_folder):
#   checkpoint_files = [os.path.join(checkpoints_folder, f) for f in os.listdir(checkpoints_folder)]
#   checkpoint_files.sort(key=lambda x: int(x.split("_")[-1]))

#   lj_energies = []
#   coulombic_energies = []
#   bond_energies = []
#   angular_energies = []
#   dihedral_energies = []
#   kinetic_energies = []
#   total_energies = []

#   for checkpoint_file in checkpoint_files:
#     LJ_energy, coulombic_energy, bond_energy, angular_energy, dihedral_energy, kinetic_energy, total_energy = get_energies_from_checkpoint(checkpoint_file)
#     lj_energies.append(LJ_energy)
#     coulombic_energies.append(coulombic_energy)
#     bond_energies.append(bond_energy)
#     angular_energies.append(angular_energy)
#     dihedral_energies.append(dihedral_energy)
#     kinetic_energies.append(kinetic_energy)
#     total_energies.append(total_energy)

  
#   lj_energies = np.array(lj_energies)
#   coulombic_energies = np.array(coulombic_energies)
#   bond_energies = np.array(bond_energies)
#   angular_energies = np.array(angular_energies)
#   dihedral_energies = np.array(dihedral_energies)
#   kinetic_energies = np.array(kinetic_energies)
#   total_energies = np.array(total_energies)

#   os.makedirs(output_folder, exist_ok=False)

#   np.save(os.path.join(output_folder, "lj_energies.npy"), lj_energies)
#   np.save(os.path.join(output_folder, "coulombic_energies.npy"), coulombic_energies)
#   np.save(os.path.join(output_folder, "bond_energies.npy"), bond_energies)
#   np.save(os.path.join(output_folder, "angular_energies.npy"), angular_energies)
#   np.save(os.path.join(output_folder, "dihedral_energies.npy"), dihedral_energies)
#   np.save(os.path.join(output_folder, "kinetic_energies.npy"), kinetic_energies)
#   np.save(os.path.join(output_folder, "total_energies.npy"), total_energies)



# if __name__ == "__main__":
#   parser = argparse.ArgumentParser()
#   parser.add_argument("checkpoints_folder", type=str)
#   parser.add_argument("output_folder", type=str)
#   args = parser.parse_args()
#   if os.path.isdir(args.checkpoints_folder):
#     main(args.checkpoints_folder, args.output_folder)
#   elif os.path.isfile(args.checkpoints_folder):
#     LJ_energy, coulombic_energy, bond_energy, angular_energy, dihedral_energy, kinetic_energy, total_energy = get_energies_from_checkpoint(args.checkpoints_folder)
#     print(f"LJ energy: {LJ_energy}")
#     print(f"Coulombic energy: {coulombic_energy}")
#     print(f"Bond energy: {bond_energy}")
#     print(f"Angular energy: {angular_energy}")
#     print(f"Dihedral energy: {dihedral_energy}")
#     print(f"Kinetic energy: {kinetic_energy}")
#     print(f"Total energy: {total_energy}")

  

