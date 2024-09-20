from openmm import *
from openmm.app import *
from openmm.unit import *
import argparse
import pickle
import json


nonbondedMethod = PME
nonbondedCutoff = 10.5 * angstrom
constraints = None
rigidWater = True

def coulomb_energy(water_scale, protein_scale, osmolyte_scale, context):
    context.setParameter("water_scale", water_scale)
    context.setParameter("protein_scale", protein_scale)
    context.setParameter("osmolyte_scale", osmolyte_scale)
    return context.getState(getEnergy=True, groups={0}).getPotentialEnergy()

def get_coulombic_interaction_energies(pdbx, forcefield, checkpoint_file, water_chain_index = 0, protein_chain_index = 1, osmolyte_chain_index = 2):
  system = forcefield.createSystem(pdbx.topology, nonbondedMethod=nonbondedMethod, nonbondedCutoff=nonbondedCutoff,
  constraints=constraints, rigidWater=rigidWater)

  water = set([a.index for a in pdbx.topology.atoms() if a.residue.chain.index == water_chain_index])
  protein = set([a.index for a in pdbx.topology.atoms() if a.residue.chain.index == protein_chain_index])
  osmolyte = set([a.index for a in pdbx.topology.atoms() if a.residue.chain.index == osmolyte_chain_index])

  for force in system.getForces():
      if isinstance(force, NonbondedForce):
        force.setForceGroup(0)
        force.addGlobalParameter("water_scale", 1)
        force.addGlobalParameter("protein_scale", 1)
        force.addGlobalParameter("osmolyte_scale", 1)
        for i in range(force.getNumParticles()):
            charge, sigma, epsilon = force.getParticleParameters(i)
            # Set the parameters to be 0 when the corresponding parameter is 0,
            # and to have their normal values when it is 1.
            param = "water_scale" if i in water else ("protein_scale" if i in protein else "osmolyte_scale")
            force.setParticleParameters(i, 0, 0, 0)
            force.addParticleParameterOffset(param, i, charge, sigma, epsilon)
        for i in range(force.getNumExceptions()):
            p1, p2, chargeProd, sigma, epsilon = force.getExceptionParameters(i)
            force.setExceptionParameters(i, p1, p2, 0, 0, 0)
      elif isinstance(force, CustomNonbondedForce):
        force.setForceGroup(1)
        force.addInteractionGroup(water, water)
      else:
        force.setForceGroup(2)

  integrator = VerletIntegrator(1*femtoseconds)
  simulation = Simulation(topology, system, integrator)
  simulation.loadState(checkpoint_file)
  context = simulation.context

  water_water_coulomb = coulomb_energy(1, 0, 0, context)
  protein_protein_coulomb = coulomb_energy(0, 1, 0, context)
  osmolyte_osmolyte_coulomb = coulomb_energy(0, 0, 1, context)

  water_protein_coulomb = coulomb_energy(1, 1, 0, context) - water_water_coulomb - protein_protein_coulomb
  water_osmolyte_coulomb = coulomb_energy(1, 0, 1, context) - water_water_coulomb - osmolyte_osmolyte_coulomb
  protein_osmolyte_coulomb = coulomb_energy(0, 1, 1, context) - protein_protein_coulomb - osmolyte_osmolyte_coulomb


  water_water_lj = context.getState(getEnergy=True, groups={1}).getPotentialEnergy().value_in_unit(kilocalories_per_mole)

  energies = {
    "water_water_coulomb": water_water_coulomb.value_in_unit(kilocalories_per_mole),
    "protein_protein_coulomb": protein_protein_coulomb.value_in_unit(kilocalories_per_mole),
    "osmolyte_osmolyte_coulomb": osmolyte_osmolyte_coulomb.value_in_unit(kilocalories_per_mole),
    "water_protein_coulomb": water_protein_coulomb.value_in_unit(kilocalories_per_mole),
    "water_osmolyte_coulomb": water_osmolyte_coulomb.value_in_unit(kilocalories_per_mole),
    "protein_osmolyte_coulomb": protein_osmolyte_coulomb.value_in_unit(kilocalories_per_mole),
    "water_water_lj": water_water_lj}
  return energies


def get_LJ_energy(pdbx, forcefield, checkpoint, group1, group2, water_chain_index = 0, protein_chain_index = 1, osmolyte_chain_index = 2):
  system = forcefield.createSystem(pdbx.topology, nonbondedMethod=nonbondedMethod, nonbondedCutoff=nonbondedCutoff,
      constraints=constraints, rigidWater=rigidWater)
  

  water = set([a.index for a in pdbx.topology.atoms() if a.residue.chain.index == water_chain_index])
  protein = set([a.index for a in pdbx.topology.atoms() if a.residue.chain.index == protein_chain_index])
  osmolyte = set([a.index for a in pdbx.topology.atoms() if a.residue.chain.index == osmolyte_chain_index])

  groups = {"water": water, "protein": protein, "osmolyte": osmolyte}

  for force in system.getForces():
    if isinstance(force, CustomNonbondedForce):
      force.setForceGroup(0)
      force.addInteractionGroup(groups[group1], groups[group2])
    else:
      force.setForceGroup(1)

  intergrator = VerletIntegrator(1*femtoseconds)
  simulation = Simulation(topology, system, intergrator)
  simulation.loadState(checkpoint)
  context2 = simulation.context

  return context2.getState(getEnergy=True, groups={0}).getPotentialEnergy().value_in_unit(kilocalories_per_mole)


def get_all_interaction_energies(pdbx, forcefield, checkpoint, config):
  if "water_chain_index" in config:
    water_chain_index = config["water_chain_index"]
  else:
    water_chain_index = 0
  if "protein_chain_index" in config:
    protein_chain_index = config["protein_chain_index"]
  else:
    protein_chain_index = 1
  if "osmolyte_chain_index" in config:
    osmolyte_chain_index = config["osmolyte_chain_index"]
  else:
    osmolyte_chain_index = 2
  energies = get_coulombic_interaction_energies(pdbx, forcefield, checkpoint, water_chain_index, protein_chain_index, osmolyte_chain_index)
  energies["protein_protein_lj"] = get_LJ_energy(pdbx, forcefield, checkpoint, "protein", "protein", water_chain_index, protein_chain_index, osmolyte_chain_index)
  energies["osmolyte_osmolyte_lj"] = get_LJ_energy(pdbx, forcefield, checkpoint, "osmolyte", "osmolyte", water_chain_index, protein_chain_index, osmolyte_chain_index)
  energies["water_protein_lj"] = get_LJ_energy(pdbx, forcefield, checkpoint, "water", "protein", water_chain_index, protein_chain_index, osmolyte_chain_index)
  energies["water_osmolyte_lj"] = get_LJ_energy(pdbx, forcefield, checkpoint, "water", "osmolyte", water_chain_index, protein_chain_index, osmolyte_chain_index)
  energies["protein_osmolyte_lj"] = get_LJ_energy(pdbx, forcefield, checkpoint, "protein", "osmolyte", water_chain_index, protein_chain_index, osmolyte_chain_index)
  energies["total_protein_protein"] = energies["protein_protein_coulomb"] + energies["protein_protein_lj"]
  energies["total_osmolyte_osmolyte"] = energies["osmolyte_osmolyte_coulomb"] + energies["osmolyte_osmolyte_lj"]
  energies["total_water_water"] = energies["water_water_coulomb"] + energies["water_water_lj"]
  energies["total_protein_water"] = energies["water_protein_coulomb"] + energies["water_protein_lj"]
  energies["total_protein_osmolyte"] = energies["protein_osmolyte_coulomb"] + energies["protein_osmolyte_lj"]
  energies["total_osmolyte_water"] = energies["water_osmolyte_coulomb"] + energies["water_osmolyte_lj"]
  return energies


def main(base_dir, config_file, checkpoint, output_file):
  config = json.load(open(config_file))
  sequence = config["SEQUENCE"] if "SEQUENCE" in config else None
  inputs_dir = f"{base_dir}/inputs"
  pdb_save_dir = f"{inputs_dir}/{sequence}_complete.pdb" if sequence else f"{inputs_dir}/{config["pdb_file_name"]}"
  pdbx = PDBFile(pdb_save_dir)
  forcefield = ForceField(*config["forcefields"])


  interaction_energies = get_all_interaction_energies(pdbx, forcefield, checkpoint, config)
  with open(output_file, "wb") as f:
    pickle.dump(interaction_energies, f)

if __name__ == "__main__":
  parser = argparse.ArgumentParser()
  parser.add_argument("base_dir", type=str)
  parser.add_argument("config_file", type=str)
  parser.add_argument("checkpoint_file", type=str)
  parser.add_argument("outputfile", type=str)
  args = parser.parse_args()
  main(args.base_dir, args.config_file, args.checkpoint_file, args.outputfile)


# def main(checkpoints_folder, output_folder):
#   os.makedirs(output_folder, exist_ok=False)
#   checkpoints = [os.path.join(checkpoints_folder, f) for f in os.listdir(checkpoints_folder)]
#   checkpoints.sort(key=lambda x: int(x.split("_")[-1]))

#   solute_coulomb_energies = []
#   solvent_coulomb_energies = []
#   solute_solvent_coulomb_energies = []
#   solute_solute_lj_energies = []
#   solute_solvent_lj_energies = []
#   solvent_solvent_lj_energies = []


#   for checkpoint in checkpoints:
#     solute_coulomb, solvent_coulomb, solute_solvent_coulomb, solute_solute_lj, solute_solvent_lj, solvent_solvent_lj = get_all_interaction_energies(checkpoint)
#     solute_coulomb_energies.append(solute_coulomb)
#     solvent_coulomb_energies.append(solvent_coulomb)
#     solute_solvent_coulomb_energies.append(solute_solvent_coulomb)
#     solute_solute_lj_energies.append(solute_solute_lj)
#     solute_solvent_lj_energies.append(solute_solvent_lj)
#     solvent_solvent_lj_energies.append(solvent_solvent_lj)

  
#   solute_coulomb = np.array(solute_coulomb_energies)
#   solvent_coulomb = np.array(solvent_coulomb_energies)
#   solute_solvent_coulomb = np.array(solute_solvent_coulomb_energies)
#   solute_solute_lj = np.array(solute_solute_lj_energies)
#   solute_solvent_lj = np.array(solute_solvent_lj_energies)
#   solvent_solvent_lj = np.array(solvent_solvent_lj_energies)


#   solute_solute_interaction_energy = solute_coulomb + solute_solute_lj
#   solute_solvent_interaction_energy = solute_solvent_coulomb + solute_solvent_lj
#   solvent_solvent_interaction_energy = solvent_coulomb + solvent_solvent_lj

#   np.save(os.path.join(output_folder, "solute_coulomb_energies.npy"), solute_coulomb_energies)
#   np.save(os.path.join(output_folder, "solvent_coulomb_energies.npy"), solvent_coulomb_energies)
#   np.save(os.path.join(output_folder, "solute_solvent_coulomb_energies.npy"), solute_solvent_coulomb_energies)
#   np.save(os.path.join(output_folder, "solute_solute_lj_energies.npy"), solute_solute_lj_energies)
#   np.save(os.path.join(output_folder, "solute_solvent_lj_energies.npy"), solute_solvent_lj_energies)
#   np.save(os.path.join(output_folder, "solvent_solvent_lj_energies.npy"), solvent_solvent_lj_energies)
#   np.save(os.path.join(output_folder, "solute_solute_interaction_energies.npy"), solute_solute_interaction_energy)
#   np.save(os.path.join(output_folder, "solute_solvent_interaction_energies.npy"), solute_solvent_interaction_energy)
#   np.save(os.path.join(output_folder, "solvent_solvent_interaction_energies.npy"), solvent_solvent_interaction_energy)



# if __name__ == "__main__":
#   parser = argparse.ArgumentParser()
#   parser.add_argument("checkpoints_folder", type=str)
#   parser.add_argument("output_folder", type=str)
#   args = parser.parse_args()

#   main(args.checkpoints_folder, args.output_folder)

