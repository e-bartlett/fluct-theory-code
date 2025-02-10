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

Before you begin, ensure that **LAMMPS** is installed on your cluster.

### Step 1: Clone the Repository

Clone the repository to your local machine:

```bash
git clone https://github.com/e-bartlett/fluct-theory-code.git
```

### Step 2: Install the LAMMPS Package

1. Navigate to the `lammps` directory:
   ```bash
   cd lammps
   ```

2. Create and activate a dedicated Conda environment named `fluc_theory_lammps`:
   ```bash
   conda create --name fluc_theory_lammps python=3.12
   conda activate fluc_theory_lammps
   ```

3. Install `pip` and the package:
   ```bash
   conda install pip
   pip install .
   ```
## Usage

Navigate to the `lammps/examples/bulk_water` directory, where you will find a `config.json` file and standard LAMMPS input files. To run the LAMMPS version of this package, you need:

1. **Standard LAMMPS Input Files**:  
   Your LAMMPS input file must be named `in.nvt` and must include **two run commands**:
   - One for equilibration.
   - One for the actual NVT simulation.

2. **Analysis Codes**:  
   Provide analysis scripts for each property you want to compute (see file specifications below).

3. **`config.json` File**:  
   This configuration file must include the following fields:
   - **`num_restarts`**: Number of NVEs to run.
   - **`restarts_dir`**: Directory to save checkpoint files (relative or absolute).
   - **`job_name`**: Unique name for the job (no spaces or slashes).
   - **`properties`**: List of property names to compute.
   - **`compute_properties_commands`**: Analysis command list, e.g., `["python script1.py", "bash script2.sh"]`.
---

### Analysis Code Specification

#### Input
Your analysis code must be executable using the following command:
```bash
command traj_j.xyz config.json property_name/output_file_j.dat
```
Here:
- `command`: Corresponds to an entry in `compute_properties_commands`.
- `traj_j.xyz`: Input trajectory file.
- `config.json`: Configuration file (2nd argument).
- `property_name/output_file_j.dat`: Output file path (3rd argument).

Your script processes one trajectory file (`traj_j.xyz`) and outputs the computed property. The package handles parallelization, so you only need to focus on processing one trajectory at a time.

#### Output
The analysis script must write results to a dat file (columns seperated by 1 space) in the specified output path (`property_name/output_file.csv`) with the following format:

| **Column**                | **Description**                                          |
|---------------------------|----------------------------------------------------------|
| `1`                       | Constant value (e.g., timestep or distance).             |
| `2`                       | Property to take the temperature derivative of.          |

See the examples/bulk_water/msd.py file for a julia example

---

### Running the NVT Simulation

1. **Activate the Conda Environment**:
   ```bash
   conda activate fluc_theory_lammps
   ```

2. **Run the Simulation**:  
   Navigate to the `examples/bulk_water` directory and run:
   ```bash
   getLammpsrestarts in.nvt config.json
   ```
   For custom configurations, create a directory with your configuration and input files, then run:
   ```bash
   getLammpsrestarts in.nvt your_config_file
   ```
   This will generate simulation checkpoints based on the specified configuration.

---

### Running NVEs

Once the NVT simulation has completed and restart files have been saved, run:
```bash
run_nve in.nvt config.json
```
This command will:
1. Generate trajectories for each NVE.
2. Run the analysis code on the trajectories.

---

### Computing Inverse Temperature Derivatives

To compute inverse temperature derivatives for properties, run:
```bash
average config.json
```
This will create a directory named `property_derivatives`, containing a CSV file for each property with the computed inverse temperature derivatives.\
If one of the properties is the mean squared displacement, you can calculate the activation energy of diffusion by adding the `--calc_act` flag to the average command. (This only works if your the one of the property names is `msd`.) \
You can also use the ----clean flag to delete all of the other files created when running these codes.
