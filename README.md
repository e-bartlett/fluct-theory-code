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

2. Create and activate a dedicated Conda environment: *Figure out if it has to be named something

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

To use this package, you will need a configuration file (`config.json`), LAMMPS input files (`in.nvt` and `in.nve`), a LAMMPS data file for your system, and the analysis scripts corresponding to each property you wish to compute. Examples 

#### `config.json`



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
   - ** `groups`**: Dictionary specificing which atoms are in which molecule to compute group group interactions.  

A restart file will be saved every `num_steps/num_restarts` timesteps. You will want this number to be large enough so that you completly sample the energy distribution of the relevant system. Typically we use `5,000 num_restarts` and `5e6 num_steps` which is equivalent to 5 ns of simulation time. However, if your system is larger or colder you may need to run for longer to accurately sample the energy distribution. A future version of this package will calculate error bars for the temperature deriviative calculation so you can get a sense of if you need to do more sampling. For now you can run the package multiple times to calculate the error. 

The `num_nve_steps` should be large enough so that you can calculate your property of interest accurately. We typically use a `num_nve_steps = 40e3` or 40 picosecond trajectories for each NVE.

If you use `groups`, it should be a dictionary mapping each molecule name to the list of atom indices it contains, for example:

```python
groups = {
    "Water": [0, 1, 2],
    "Urea": [3, 4, 5, 6, 7]
}
```

When `groups` is provided, the activation energy is decomposed by group, yielding contributions such as:

* Water–Water potential energy
* Water–Urea potential energy
* Urea–Urea potential energy
* Kinetic energy components

This lets you see how each molecular group contributes to the total activation energy.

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
- **`--hold`**: All commands accept the hold flag which generates the slurm script but doesn't submit it
- **`--headers [path to header file]`**: use difference headers than the ones you configured the project with. See headers section.
- **`debug_analyis`**: runs 1 short nve and your analsyis code on the nve. Useful for making sure your analysis code in in the correct format

## Headers

The `${restart_list}` template variable is replaced at runtime with the list of restart indices.  
It can be either a comma-separated list (e.g., `1,5,7`) or a range (e.g., `1-50`):

If your cluster uses bash you should have have something like this in your headers file.
```bash
#SBATCH --array=${restart_list}
---

# dg(r)/dβ from a LAMMPS run 

Save a trajectory and the energy, then
compute everything in Python. Works with any
LAMMPS version.

## Introduction

From one simulation, for every saved frame, compute `g(r)` and note the energy
`E`. Then, with `β = 1/(kB T)`:

```
dg(r)/dβ = <g(r)><E> - <g(r) E>       (minus the covariance of g(r) with E)
```

`dg/dβ` is in the energy units of `E` (kcal/mol for `units real`).

Example files are in `rdf/water/*`

(Piskulich & Thompson, *J. Chem. Phys.* **152**, 011102 (2020).)

## Step 1 — add four lines to your LAMMPS input

Put these just before your production `run`:

```lammps
group        oxy type 1
dump         d1 oxy custom 100 traj.lammpstrj id type x y z
dump_modify  d1 format float %.15g
fix          ep all print 100 "$(step) $(etotal:%.15g)" file energy.txt screen no
```

- **Same interval (here 100) in both**
- Dump only the atom types you need (here oxygen); it keeps the file small.
- Which energy: **NVT → `etotal`**;
  **NPT → `enthalpy`**.
- Orthogonal boxes only.

## Step 2 — run the script

Needs Python with `numpy` (and `matplotlib` if you want a plot).

```bash
python scripts/rdf_dbeta_posthoc.py traj.lammpstrj energy.txt --types 1 1 --plot rdf_dbeta.png
```

Options you might change:

| option | meaning | default |
|---|---|---|
| `--types A B` | pair of atom types (e.g. `1 2` for O–H) | `1 1` |
| `--rmax` | largest r | half the box |
| `--nbins` | number of bins | 200 |
| `--nblocks` | blocks for error bars | 5 |
| `--skip` | ignore frames before this timestep (equilibration) | 0 |

## Step 3 — read the output

`rdf_dbeta.txt` has four columns:

```
r   g(r)   dg/dβ   dg/dβ_err
```

Raising β means cooling, so `dg/dβ > 0` means cooling adds neighbors at that distance
(and heating removes them). That's what you see at the first peak of water. 
## Tips

- This needs **long** runs. `g(r)` converges fast, its derivative does not; for water,
  ~2 ns sampled every 100 fs gives a clean curve.
- Saving frames more often than every ~100 fs adds little (neighboring frames are
  correlated).






