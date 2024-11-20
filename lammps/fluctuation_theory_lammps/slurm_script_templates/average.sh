#!/bin/bash
# Replaces these headers with the proper configuration for your specific cluster

#SBATCH --job-name=${job_name}
#SBATCH --partition=sixhour
#SBATCH --output=logs/averaging_%A.out
#SBATCH --nodes=5
#SBATCH --ntasks-per-node=20
#SBATCH --time=6:00:00

echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluc_theory_lammps

python -c '
from fluctuation_theory_lammps.averaging import Averager
Averager("${config_file}").get_temperature_derivative()
'
echo Ending Time is `date`
exit 0
