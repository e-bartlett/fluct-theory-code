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

## Usage

### (No Code)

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

## Writing Custom Simulation Code

If you want to implement custom simulation logic (e.g., using a different integrator or other modifications), follow these steps:

1. **Create a Subclass**: Subclass the `NVTCheckpointGenerator` class.
2. **Override `generate_simulation`**: Implement a `generate_simulation` method that returns an OpenMM simulation object.
3. **Instantiate and Submit**: Create an instance of your subclass using `YourSubclass(config_file)` and submit the NVT simulation to the cluster by calling `yoursubclass.submit_job()`.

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

For more information, see the [example script](examples/bulk_water/bulk_water.py).

