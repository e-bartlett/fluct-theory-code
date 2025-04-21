#!/bin/bash
#SBATCH --job-name=nvt_traj_jobs_array_Bulk_Water_No_Code
#SBATCH --partition=sixhour
#SBATCH --output=./nvt_Bulk_Water_No_Code.log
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
from fluctuation_theory_temperature_derivative.CheckpointGenerator import NVTSimpleSystem
NVTSimpleSystem("bulk_water.json").run()
'

echo Ending Time is `date`
exit 0
