#!/bin/bash
#SBATCH --job-name=nvt_traj_jobs_array_Bulk_Water_Simulation
#SBATCH --partition=sixhour
#SBATCH --output=./nvt_Bulk_Water_Simulation.log
#SBATCH --nodes=1
#SBATCH --array=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu          
#SBATCH --constraint=double
#SBATCH --time=6:00:00

# activate conda environment with openmm
echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluctuation_theory

python -c '
import importlib.util 
import sys
spec = importlib.util.spec_from_file_location("package", "/kuhpc/scratch/thompson/i007s230/git_repos/fluct-theory-code/examples/bulk_water/bulk_water.py")
package = importlib.util.module_from_spec(spec)
sys.modules["package"] = package
spec.loader.exec_module(package)

package.BulkWaterNVTGenerator("bulk_water.json").run()
'

echo Ending Time is `date`
exit 0
