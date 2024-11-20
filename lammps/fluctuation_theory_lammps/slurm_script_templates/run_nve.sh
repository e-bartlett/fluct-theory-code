#!/bin/bash
# Replaces these headers with the proper configuration for your specific cluster

#SBATCH --job-name=${job_name}_nve
#SBATCH --partition=sixhour
#SBATCH --output=logs/nvt_%A_%a.out
#SBATCH --nodes=1
#SBATCH --array=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu          
#SBATCH --constraint=double
#SBATCH --time=6:00:00
#SBATCH --array=1-${num_restarts}

echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluc_theory_lammps


# replace with the paths to your input files
python <<EOF
from fluctuation_theory_lammps.run_nves import NVERunner
NVERunner("${lammps_file}", "${config_file}", $${SLURM_ARRAY_TASK_ID}).run_nve()
EOF

# compute properties from the trajs
${compute_properties_commands}


echo Ending Time is `date`
exit 0
