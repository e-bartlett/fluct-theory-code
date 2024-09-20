import os
import pickle
import numpy as np
import argparse
def main(energies_dir, output_dir):
  energy_decompositions = [os.path.join(energies_dir, f) for f in os.listdir(energies_dir) if "decomposition" in f]
  energy_interactions = [os.path.join(energies_dir, f) for f in os.listdir(energies_dir) if "interaction" in f]

  energy_decompositions.sort(key = lambda x: int(x.split("_")[-1]))
  energy_interactions.sort(key = lambda x: int(x.split("_")[-1]))


  lj_energies = []
  coulombic_energies = []
  bond_energies = []
  angular_energies = []
  dihedral_energies = []
  kinetic_energies = []
  total_energies = []

  total_protein_protein = []
  total_osmolyte_osmolyte = []
  total_water_water = []
  total_protein_water = []
  total_protein_osmolyte = []
  total_osmolyte_water = []

  for path in energy_decompositions:
    with open(path, 'rb') as f:
      energy_decomposition = pickle.load(f)
    
    lj_energies.append(energy_decomposition["LJ"])
    coulombic_energies.append(energy_decomposition["coulombic"])
    bond_energies.append(energy_decomposition["bond"])
    angular_energies.append(energy_decomposition["angular"])
    dihedral_energies.append(energy_decomposition["dihedral"])
    kinetic_energies.append(energy_decomposition["kinetic"])
    total_energies.append(energy_decomposition["total"])

  for path in energy_interactions:
    with open(path, 'rb') as f:
      energy_interaction = pickle.load(f)

    total_protein_protein.append(energy_interaction["total_protein_protein"])
    total_osmolyte_osmolyte.append(energy_interaction["total_osmolyte_osmolyte"])
    total_water_water.append(energy_interaction["total_water_water"])
    total_protein_water.append(energy_interaction["total_protein_water"])
    total_protein_osmolyte.append(energy_interaction["total_protein_osmolyte"])
    total_osmolyte_water.append(energy_interaction["total_osmolyte_water"])


  lj_energies = np.array(lj_energies)
  coulombic_energies = np.array(coulombic_energies)
  bond_energies = np.array(bond_energies)
  angular_energies = np.array(angular_energies)
  dihedral_energies = np.array(dihedral_energies)
  kinetic_energies = np.array(kinetic_energies)
  total_energies = np.array(total_energies)
  total_protein_protein = np.array(total_protein_protein)
  total_osmolyte_osmolyte = np.array(total_osmolyte_osmolyte)
  total_water_water = np.array(total_water_water)
  total_protein_water = np.array(total_protein_water)
  total_protein_osmolyte = np.array(total_protein_osmolyte)
  total_osmolyte_water = np.array(total_osmolyte_water)


  os.mkdir(output_dir)

  np.save(os.path.join(output_dir, "lj_energies.npy"), lj_energies)
  np.save(os.path.join(output_dir, "coulombic_energies.npy"), coulombic_energies)
  np.save(os.path.join(output_dir, "bond_energies.npy"), bond_energies)
  np.save(os.path.join(output_dir, "angular_energies.npy"), angular_energies)
  np.save(os.path.join(output_dir, "dihedral_energies.npy"), dihedral_energies)
  np.save(os.path.join(output_dir, "kinetic_energies.npy"), kinetic_energies)
  np.save(os.path.join(output_dir, "total_energies.npy"), total_energies)
  np.save(os.path.join(output_dir, "total_protein_protein.npy"), total_protein_protein)
  np.save(os.path.join(output_dir, "total_osmolyte_osmolyte.npy"), total_osmolyte_osmolyte)
  np.save(os.path.join(output_dir, "total_water_water.npy"), total_water_water)
  np.save(os.path.join(output_dir, "total_protein_water.npy"), total_protein_water)
  np.save(os.path.join(output_dir, "total_protein_osmolyte.npy"), total_protein_osmolyte)
  np.save(os.path.join(output_dir, "total_osmolyte_water.npy"), total_osmolyte_water)


if __name__ == "__main__":
  parser = argparse.ArgumentParser()
  parser.add_argument("energies_dir", type=str)
  parser.add_argument("output_dir", type=str)
  args = parser.parse_args()
  main(args.energies_dir, args.output_dir)