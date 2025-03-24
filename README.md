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

# Fluctuation Theory Code (LAMMPS)

## Installation Instructions

Before you begin, ensure that **LAMMPS** is installed on your cluster.

### Step 1: Clone the Repository

Clone the repository to your local machine by running:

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
3. Confiugre the package to your cluster.
     Go to the fluct-theory-code/lammps/fluctuation_theory_lammps/slurm_script_headers directory and modify each slurm script header so it matches what you use for the headers when you submit jobs to your cluster.
3. Install `pip` and the package:

   ```bash
   conda install pip
   pip install .
   ```

---

## Usage

Navigate to the `lammps/examples/bulk_water` directory, where you will find a `config.json` file and standard LAMMPS input files. To run the LAMMPS version of this package, follow these instructions:

1. **LAMMPS Input Files**:  
   Your LAMMPS input file should be named `in.nvt`, and it must include **two run commands**:
   - One for equilibration.
   - One for the actual NVT simulation.

2. **Analysis Codes**:  
   Provide analysis scripts for each property you want to compute (see specifications below).

3. **`config.json` File**:  
   This configuration file must contain the following fields:
   - **`num_restarts`**: Number of NVEs to run.
   - **`job_name`**: Unique name for the job (no spaces or slashes).
   - **`num_steps`**:Number of steps for the NVT Run
   - **`num_nve_steps`**: Number of steps in each NVE Run,
   - **`properties`**: List of property names to compute.
   - **`compute_properties_commands`**: List of analysis commands (e.g., `["python script1.py", "bash script2.sh"]`).

---

### Analysis Code Specification

#### Input

Your analysis code must be executable with the following command:

```bash
command traj_j.xyz config.json property_name/output_file_j.dat
```

Where:
- `command`: Corresponds to an entry in `compute_properties_commands`.
- `traj_j.xyz`: Input trajectory file.
- `config.json`: Configuration file (2nd argument).
- `property_name/output_file_j.dat`: Output file path (3rd argument).

The script should process one trajectory file (`traj_j.xyz`) and output the computed property. The package handles parallelization, so you only need to focus on processing one trajectory at a time.
See  

#### Output

The analysis script must write results to a `.dat` file (columns separated by one space) at the specified output path (`property_name/output_file.dat`). The file format should be:

| **Column** | **Description**                                            |
|------------|------------------------------------------------------------|
| `1`        | Constant value (e.g., timestep or distance).               |
| `2`        | Property to take the temperature derivative of.            |

See the [python example](lammps/examples/bulk_water/msd.py) or the [fortran example](lammps/examples/bulk_water/msd.f90)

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

   This will generate a lammps input file `in_modified.nvt` that generates simulation checkpoints based on the specified configuration. In the `checkpoints/` dir. Then a slurm script is submited that runs the lammps job.

---

### Running NVEs
If you would like to use the fortran example to calculate the msd. Compilie the fortran code into an executable named calc_msd. If you would like to only use the python version delete the fortran parts of the config.json file.

Once the NVT simulation is complete and restart files are saved, run:

```bash
run_nve in.nvt config.json
```

This command will:
1. Generate trajectories for each NVE.
2. Run the analysis code on the trajectories.

Similar to the nvt each nve gets it's own lammps input file titled `nve_lammps_inputs/in_modified_1.nve` where 1 is the job number. There will be `num_restarts` number of nve files generated.
The trajectories for each nve goes in the `trajs/traj_{traj_number}.xyz` file. For each property a directory is created storing the calcuation of that property for each nve. The directories are by the name of the property in the config file.

---

### Computing Inverse Temperature Derivatives

To compute inverse temperature derivatives for properties, run:

```bash
average config.json
```

This will create a directory named `property_derivatives`, containing a CSV file for each property with the computed inverse temperature derivatives.

If one of the properties is the mean squared displacement, you can calculate the activation energy of diffusion by adding the `--calc_act` flag to the average command. (This only works if one of the property names is `msd` or `msd_atom_type` like `msd_water`.)

You can also use the `--clean` flag to delete all files created during the process. \

Additionally adding the `--compress` flag will compress the trajectories.

---

## Project Layout

When using `fluc-theory-code` for your own system, the layout should be as follows:

```
your_project_name/       # This can be any name you choose
├── config.json          # Configuration file
├── in.nvt               # LAMMPS input file
├── property1.py         # Example property analysis script
├── property2_executable # Another analysis script or executable
```

If you don't want to place your property calculation codes in the same directory as the input files, you can specify an absolute path when providing the commands in `config.json` (see the analysis code specifications).

After running all three steps, your project directory will look like this:

```
your_project_name/
├── config.json
├── in.nvt
├── property1.py
├── property2_executable
├── root/
├── checkpoints/
│   ├── file1.txt
│   ├── file2.txt
├── logs/
│   ├── nvt_log.out
│   ├── nve_log1.out
│   ├── nve_log2.out
├── energies/
│   ├── energy_1.txt
│   ├── energy_2.txt
├── property1/
│   ├── 1.dat
│   ├── 2.dat
├── property2/
│   ├── 1.dat
│   ├── 2.dat
├── trajs/
│   ├── traj1.xyz
│   ├── traj2.xyz
├── traj.xyz (nvt_traj)
```
## Other Helpful Commands
- **`rerun_analysis`**: Runs the analysis code from the NVE step but does not rerun the NVEs.
- **`run_missing`**: Finds all of energy files and trajectories that are missing and only runs those NVEs.
---






