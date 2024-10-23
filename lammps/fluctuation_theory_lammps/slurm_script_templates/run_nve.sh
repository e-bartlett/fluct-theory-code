#!/bin/bash
# Replaces these headers with the proper configuration for your specific cluster

#SBATCH --job-name=nvt
#SBATCH --partition=sixhour
#SBATCH --output=logs/nvt_%A.out
#SBATCH --nodes=1
#SBATCH --array=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu          
#SBATCH --constraint=double
#SBATCH --time=6:00:00
#SBATCH --array=1-25

echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluc_theory_lammps


# replace with the paths to your input files
run_nve in.nvt config.json $SLURM_ARRAY_TASK_ID

echo Ending Time is `date`
exit 0
