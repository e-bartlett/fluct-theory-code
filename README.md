# `fluct-theory-code` (OpenMM)

## Installation Instructions 

1. **Clone the Repository and move into it:**

   ```bash
   git clone https://github.com/e-bartlett/fluct-theory-code.git
   cd fluct-theory-code
   ```
   

2. **Create and Activate a Conda Environment:**

   Create a dedicated environment named `fluctuation_theory`:

   ```bash
   conda create --name fluctuation_theory
   conda activate fluctuation_theory
   ```
3. **Install OpenMM in the conda environment:**
   ```bash
   conda install -c conda-forge openmm
   ```

5. **Install the Package:**

   ```bash
   pip install .
   ```

## Usage

### Running Simulations Without Custom Code

In the `/examples/bulk_water_no_code` directory, there is a sample configuration file (`bulk_water.json`) and a structure file (`water.pdb`). To run the "No Code" version of the package, you need:

1. A `.pdb` file representing the molecular structure.
2. A `config.json` file with the simulation parameters.

The `config.json` file should include the following fields:

- **`temperature`**: Simulation temperature in Kelvin.
- **`total_simulation_steps`**: Total number of simulation steps.
- **`dt`**: Time step in picoseconds.
- **`checkpoints_dir`**: Directory to save checkpoint files.
- **`num_checkpoints`**: Number of checkpoints to save.
- **`equilibration_steps`**: Number of equilibration steps.
- **`pdb_file`**: Absolute path to the `.pdb` file.
- **`job_name`**: Unique name for the job (no spaces or slashes).
- **`log_dir`**: Directory to save SLURM script logs.
- **`force_fields`**: List of force fields to use in the simulation.

Refer to the [OpenMM Documentation](http://docs.openmm.org/latest/userguide/application/02_running_sims.html) for more details on required `.pdb` files and supported force fields. You can view a sample configuration in the `examples/bulk_water_no_code/bulk_water.json` file.

#### Running the Simulation

Navigate to the `examples/bulk_water_no_code` directory and run:

```bash
getCheckpoints bulk_water.json
```

For your custom configuration, use:

```bash
getCheckpoints your_config_file.json
```

This will generate simulation checkpoints as specified in your configuration file.

### Writing Custom Simulation Code

If you want to implement custom simulation logic, such as using a different integrator, follow these steps:

1. **Create a Subclass**: Subclass the `NVTCheckpointGenerator` class.
2. **Override `generate_simulation`**: Implement the `generate_simulation` method to return an OpenMM `Simulation` object.
3. **Instantiate and Submit**: Create an instance of your subclass using `YourSubclass(config_file)` and submit the simulation to the cluster by calling `yoursubclass.submit_job()`.

### Configuration Requirements

You will need a `config.json` file containing the following fields:

| **Field**                | **Description**                                          |
|--------------------------|----------------------------------------------------------|
| `temperature`            | Simulation temperature in Kelvin.                        |
| `total_simulation_steps` | Total number of simulation steps.                         |
| `dt`                     | Time step in picoseconds.                                 |
| `checkpoints_dir`        | Directory to save checkpoint files.                       |
| `num_checkpoints`        | Number of checkpoints to save.                            |
| `equilibration_steps`    | Number of equilibration steps before production run.      |
| `job_name`               | Unique name for the job (no spaces or slashes).           |
| `log_dir`                | Directory to save SLURM script logs.                      |

### Example Usage

For a complete example, see the [example script](examples/bulk_water/bulk_water.py).

---

# `fluct-theory-code` (LAMMPS)

## Installation Instructions
Before staritng these instructiions make sure that Lammps is installed on your cluster

1. **Clone the Repository:**

   ```bash
   git clone https://github.com/e-bartlett/fluct-theory-code.git
   ```

2. **Install the LAMMPS Package:**

   Move to the `lammps` directory and install the package in a dedicated Conda environment named `fluc_theory_lammps`:

   ```bash
   cd lammps
   conda create --name fluc_theory_lammps
   conda activate fluc_theory_lammps
   conda install pip
   pip install .
   ```

## Usage

In the `lammps/examples/bulk_water` directory, there is a `config.json` file and the standard LAMMPS input files. To run the LAMMPS version of this package, you need:

1. The standard LAMMPS input files (your lammps input file must be named in.nvt and **must include 2 run commands** 1 for equilibration and 1 for the actual nvt simulation).
2. A `config.json` file with the following fields:

- **`num_restarts`**: Number of NVEs to run.
- **`num_steps`**: Total number of simulation steps.
- **`dt`**: Time step in picoseconds.
- **`restarts_dir`**: Absolute path to the directory to save checkpoint files.
- ** `job_name`**:Unique name for the job (no spaces or slashes)
- **`log_dir`**: Directory to save SLURM script logs.

### Running the Simulation
First Activate the conda enviornment with 

```bash
conda activate fluc_theory_lammps
```

Then Navigate to the `examples/bulk_water` directory and run:

```bash
getLammpsrestarts in.nvt config.json
```

For your custom configuration, use:

```bash
getLammpsrestarts your_lammps_file your_config_file
```

This will generate simulation checkpoints as specified in your configuration file.


### Running NVEs
After your nvt simulation is done running and saving the restart files. You can run 
```bash
run_nve in.nvt config.json
```
to get the trajectories from each NVE.
