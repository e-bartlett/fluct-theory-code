#!/bin/bash
# Replaces these headers with the proper configuration for your specific cluster

#SBATCH --job-name=${job_name}
#SBATCH --partition=sixhour
#SBATCH --output=logs/${job_name}_nvt_%A.out
#SBATCH --nodes=1
#SBATCH --array=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu          
#SBATCH --constraint=double
#SBATCH --time=6:00:00

echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluc_theory_lammps

python -c '
from fluctuation_theory_lammps.generate_checkpoints import RestartGenerator
RestartGenerator("${lammps_file}", "${config_file}", False).generate()
'
echo Ending Time is `date`
exit 0
