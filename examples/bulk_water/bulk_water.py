from fluctuation_theory_temperature_derivative.CheckpointGenerator import NVTCheckpointGenerator
from openmm import *
from openmm.app import *
from openmm.unit import *
class BulkWaterNVTGenerator(NVTCheckpointGenerator):
  def __init__(self, config_file):
    super().__init__(config_file)
    self.pdb_file = self.config["pdb_file"]
  def generate_simulation(self):
    pdbx = PDBFile(self.pdb_file)
    forcefield = ForceField("amber14/tip3p.xml")
    # System Configuration
    nonbondedMethod = PME
    nonbondedCutoff = 10.5 * angstrom
    constraints = HBonds
    rigidWater = True
    # Prepare the Simulation
    print('Building system...', flush=True)
    topology = pdbx.topology
    positions = pdbx.positions
    system = forcefield.createSystem(topology, nonbondedMethod=nonbondedMethod, nonbondedCutoff=nonbondedCutoff,
        constraints=constraints, rigidWater=rigidWater)
    integrator = NoseHooverIntegrator(self.temperature, 1/(200 * femtoseconds), self.dt)
    simulation = Simulation(topology, system, integrator)
    simulation.context.setPositions(positions)
    return simulation


if __name__ == "__main__":
  my_nvt_generator = BulkWaterNVTGenerator("bulk_water.json")
  my_nvt_generator.submit_job()