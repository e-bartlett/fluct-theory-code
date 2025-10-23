# Fluctuation Theory Code (LAMMPS)

This repository provides an implementation of Fluctuation Theory for Dynamics (FTD) for use with the LAMMPS molecular dynamics simulator.

FTD is a method for calculating activation energies from single-temperaure simulations, by computing the analytical temperature derivative of canonical ensemble averages that determine rate constants or timescales. 

Practically, the method works by:

1. Running a canonical (_NVT_) simulation.

2. Sampling microcanonical (_NVE_) trajectories from it.

3. Using these NVE trajectories to compute the relevant dynamics.

4. Evaluating the temperature derivative of the timescale of interest, which relates to the activation energy.

This package automates the entire workflow, designed to work with LAMMPS, enabling calculation of the temperature derivative of a user-defined rate constant or timescale directly from a single-temperature simulation.

(Add features section, including group-group interactions or energetic decompositions)

## Documentation

A quick-start guide is provided below. For more details, please read the documentation (link) and the references.

## References

1. O. O. Mesele and W. H. Thompson, “Removing the barrier to the calculation of activation energies,” J. Chem. Phys. **145**, 134107 (2016) [https://doi.org/10.1063/1.4964284].

2. Z. A. Piskulich, O. O. Mesele, and W. H. Thompson, "Removing the barrier to the calculation of activation energies: Diffusion coefficients and reorientation times in liquid water." J. Chem. Phys. **147**, 134103 (2017) [https://doi.org/10.1063/1.4997723]

3. Z. A. Piskulich, O. O. Mesele, and W. H. Thompson, "Activation Energies and Beyond," J. Phys. Chem. A **123**, 7185-7194 (2019) [https://doi.org/10.1021/acs.jpca.9b03967]

---

## Installation 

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

2. Create and activate a dedicated Conda environment:
   ```bash
   conda create --name fluc_theory_lammps python=3.12
   conda activate fluc_theory_lammps
   ```
   
3. Configure the package to your cluster:
     Navigate to `fluct-theory-code/lammps/fluctuation_theory_lammps/slurm_script_headers` and update the SLURM script headers so they match the requirements of your cluster.
   
4. Install `pip` and the package:

   ```bash
   conda install pip
   pip install .
   ```
---

## Input files

To use this package, prepare a configuration file (`config.json`), a LAMMPS input file (`in.nvt`), a LAMMPS data file for your system, and the analysis scripts for the properties you want to compute. Example files are available in `fluct-theory-code/lammps/examples/bulk_water/`, where the LAMMPS data file is named `data.water` and two analysis scripts for computing the mean-squared displacement are `msd.f90` and `msd.py`.

#### `config.json`

The `config.json` file defines user-controlled settings for running simulations and analyses.

- **`job_name`** *(str)* — The name of the job. This identifier will appear in output files and directories generated during the run. **This field must not contain spaces or slashes.**

- **`num_steps`** *(int)* — The total number of NVT steps to perform. The simulation timestep and step frequency should be defined in the LAMMPS input file.

- **`num_restarts`** *(int)* — The number of restart files to generate from the NVT simulation. The restart frequency is determined as `num_steps / num_restarts`.

- **`restarts_dir`** *(str)* — The path to the directory where restart files will be written.

- **`num_nve_steps`** *(int)* — The total number of NVE steps to run after the NVT phase.

- **`dump_frequency`** *(int)* — The frequency (in timesteps) at which atomic positions and energetic data are written during the NVE simulation.

- **`properties`** *(list of str)* — A tag or list of tags identifying the physical properties for which temperature derivatives will be computed. Multiple properties can be specified as a comma-separated list, and each must correspond to a matching entry in `compute_properties_commands`. 

- **`compute_properties_commands`** *(list of str)* — The command(s) used to execute user-defined analysis scripts or programs. Multiple commands can be specified as a comma-separated list, and each must correspond to a matching entry in `properties`. 
Examples include:
  - `"python msd.py"`
  - `"./msd.f90"`

These parameters allow flexible control of the simulation workflow, data output, and property analysis routines.


## Usage

Information about working directory and step-by-step workflow.

---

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
   - **`num_steps`**: Number of steps for the NVT run.
   - **`num_nve_steps`**: Number of steps in each NVE run.
   - **`properties`**: List of property names to compute.
   - **`compute_properties_commands`**: List of analysis commands (e.g., `["python script1.py", "bash script2.sh"]`).

A restart file will be saved every `num_steps/num_restarts` timesteps. You will want this number to be large enough so that you completly sample the energy distribution of the relevant system. Typically we use `5,000 num_restarts` and `5e6 num_steps` which is equivalent to 5 ns of simulation time. However, if your system is larger or colder you may need to run for longer to accurately sample the energy distribution. A future version of this package will calculate error bars for the temperature deriviative calculation so you can get a sense of if you need to do more sampling. For now you can run the package multiple times to calculate the error. 

The `num_nve_steps` should be large enough so that you can calculate your property of interest accurately. We typically use a `num_nve_steps = 40e3` or 40 picosecond trajectories for each NVE.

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

   This will generate a lammps input file `in_modified.nvt` that generates simulation checkpoints based on the specified configuration in the `checkpoints/` dir. Then a slurm script is submitted that runs the LAMMPS job.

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






