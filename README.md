# fluct-theory-code

## Installation Instructions

1. Clone the repository:
   ```bash
   git clone https://github.com/e-bartlett/fluct-theory-code.git
   ```

2. Install the package using Conda in a dedicated environment called `fluctuation_theory`:
   ```bash
   conda create --name fluctuation_theory
   conda activate fluctuation_theory
   conda install .
   ```

## Examples

### Bulk Water Simulation (No Code)

In the `/examples/bulk_water_no_code` directory, there is a `bulk_water.json` config file and a `water.pdb` input file. To run the "No Code" version of this package, you need a `.pdb` file and a `config.json` file for your system.

The `config.json` file should include the following fields:

- **temperature**: Simulation temperature in Kelvin.
- **total_simulation_steps**: Total number of simulation steps.
- **dt**: Time step in picoseconds.
- **checkpoints_dir**: Directory to save checkpoint files.
- **num_checkpoints**: Number of checkpoints to save.
- **equilibration_steps**: Number of equilibration steps.
- **pdb_file**: Absolute path to your `.pdb` file.
- **job_name**: Unique name for the job (no spaces or slashes).
- **log_dir**: Directory to save the SLURM script logs.
- **force_fields**: List of force fields to use in the simulation.

Refer to the [OpenMM Documentation](http://docs.openmm.org/latest/userguide/application/02_running_sims.html) for more details on the required `.pdb` files and supported force fields. You can view a sample configuration in the `examples/bulk_water_no_code/bulk_water.json` file.

#### Getting Checkpoints

To get the checkpoints for the example code
Navigate to the `examples/bulk_water_no_code` directory and run:

```bash
getCheckpoints bulk_water.json
```

for your own code run

```bash
getCheckpoints your_config_file.json
```

This will generate the simulation checkpoints as specified in your configuration file.
