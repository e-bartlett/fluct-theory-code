from openmm import *
from openmm.app import *
from openmm.unit import *
import json
from pathlib import Path
import sys
from string import Template
import os
import importlib.resources as pkg_resources
class NVTCheckpointGenerator:
  SEED = 0
  def __init__(self, config_file):
    self.config_file = config_file
    with open(config_file, "r") as json_file:
      self.config = json.load(json_file)
    self.temperature = self.config["temperature"]
    self.total_simulation_steps = int(self.config["total_simulation_steps"])
    self.checkpoints_dir = self.config["checkpoints_dir"]
    self.num_checkpoints = int(self.config["num_checkpoints"])
    self.equilibratation_steps = int(self.config["equilibratation_steps"])
    self.job_name = self.config["job_name"]
    self.log_dir = self.config["log_dir"]
    self.dt = self.config["dt"]
    self.simulation = None
    self.slurm_script_template = "nvt_template.sh"
  def get_simulation(self) -> Simulation:
    return self.simulation
  def generate_simulation(self) -> Simulation:
    raise NotImplementedError("Subclasses must implement this method")
  def set_simulation(self):
    self.simulation = self.generate_simulation()
  def equilibrate(self):
    self.simulation.minimizeEnergy()
    print('Equilibrating...', flush=True)
    self.simulation.context.setVelocitiesToTemperature(self.temperature, NVTCheckpointGenerator.SEED)
    self.simulation.step(self.equilibratation_steps)
  
  def generate_checkpoints(self):
    os.makedirs(self.checkpoints_dir, exist_ok=True)
    for i in range(self.num_checkpoints):
      print(f'Simulating {i}/{self.num_checkpoints} picoseconds', flush=True)
      self.simulation.step(int(self.total_simulation_steps/self.num_checkpoints))
      self.simulation.saveState(f"{self.checkpoints_dir}/checkpoint_{i}")
  
  def run(self):
    self.set_simulation()
    self.equilibrate()
    self.generate_checkpoints()
  
  def prepare_substitutions(self):
    subclass_file_path = Path(sys.modules['__main__'].__file__)
    subclass_name = self.__class__.__name__
    
    self.substitutions = {
      "subclass_file_path": subclass_file_path,
      "subclass_name": subclass_name,
      "job_name": self.job_name,
      "log_dir": self.log_dir,
      "config_file": self.config_file
    }
  def generate_slurm_script(self):
    templates_dir = pkg_resources.files("fluctuation_theory_temperature_derivative.slurm_script_templates")
    with open(templates_dir.joinpath(self.slurm_script_template), "r") as file:
      template = Template(file.read())
    slurm_script = template.substitute(self.substitutions)
    self.slurm_file_name = pkg_resources.files("fluctuation_theory_temperature_derivative.generated_slurm_scripts").joinpath(f"{self.job_name}.sh")
    with open(self.slurm_file_name, "w") as file:
      file.write(slurm_script)
  def submit_job(self):
    self.prepare_substitutions()
    self.generate_slurm_script()
    os.system(f"sbatch {self.slurm_file_name}")

class NVTSimpleSystem(NVTCheckpointGenerator):
  def __init__(self, config_file):
    super().__init__(config_file)
    self.pdb_file = self.config["pdb_file"]
    self.force_fields = self.config["force_fields"]
    self.nonbonded_method = self.config["nonbonded_method"] if "nonbonded_method" in self.config else PME
    self.nonbondedCutoff = self.config["nonbondedCutoff"] if "nonbondedCutoff" in self.config else 10.5 * angstrom
    self.constraints = self.config["constraints"] if "constraints" in self.config else HBonds
    self.rigidWater = self.config["rigidWater"] if "rigidWater" in self.config else True
    self.slurm_script_template = "nvt_template_no_code.sh"
  def generate_simulation(self):
    pdbx = PDBFile(self.pdb_file)
    forcefield = ForceField(*self.force_fields)
    # Prepare the Simulation
    print('Building system...', flush=True)
    topology = pdbx.topology
    positions = pdbx.positions
    system = forcefield.createSystem(topology, nonbondedMethod=self.nonbonded_method, nonbondedCutoff=self.nonbondedCutoff,
        constraints=self.constraints, rigidWater=self.rigidWater)
    integrator = NoseHooverIntegrator(self.temperature, 1/(200 * femtoseconds), self.dt)
    simulation = Simulation(topology, system, integrator)
    simulation.context.setPositions(positions)
    return simulation
  def prepare_substitutions(self):
    self.substitutions = {
      "job_name": self.job_name,
      "log_dir": self.log_dir,
      "config_file": self.config_file
    }