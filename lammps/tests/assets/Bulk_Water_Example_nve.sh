#!/bin/bash
# Replaces these headers with the proper configuration for your specific cluster
#SBATCH --job-name=Bulk_Water_Example_nve
#SBATCH --partition=thompson,sixhour
#SBATCH --output=logs/Bulk_Water_Example_nve_%A_%a.out
#SBATCH --nodes=2
#SBATCH --constraint=avx512
#SBATCH --ntasks-per-node=10
#SBATCH --time=6:00:00
#SBATCH --array=1-25

echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluc_theory_lammps


# replace with the paths to your input files
python <<EOF
from fluctuation_theory_lammps.run_nves import NVERunner
NVERunner("in.nvt", "config.json", ${SLURM_ARRAY_TASK_ID}).run_nve()
EOF
module load lammps
export OMP_NUM_THREADS=10
mpirun -np 2 lmp_mpi -in nve_lammps_inputs/in_modified_${SLURM_ARRAY_TASK_ID}.nve
get_energy logs/lammps_log_${SLURM_ARRAY_TASK_ID} energies/energy_${SLURM_ARRAY_TASK_ID}.txt
# compute properties from the trajs
python msd.py trajs/traj_${SLURM_ARRAY_TASK_ID}.xyz config.json msd/${SLURM_ARRAY_TASK_ID}.dat


echo Ending Time is `date`
exit 0
