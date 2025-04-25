#!/bin/bash
#SBATCH --job-name=Bulk_Water_Example
#SBATCH --partition=thompson
#SBATCH --output=logs/Bulk_Water_Example_nvt_%A.out
#SBATCH --nodes=2
#SBATCH --array=1
#SBATCH --ntasks-per-node=10 
#SBATCH --time=18:00:00
echo Time is `date`
echo Directory is `pwd`

module purge
module load lammps
source activate base
conda activate fluc_theory_lammps

python -c '
from fluctuation_theory_lammps.generate_checkpoints import RestartGenerator
RestartGenerator("in.nvt", "config.json").generate()
'
export OMP_NUM_THREADS=10
mpirun -np 2 lmp_mpi -in in_modified.nvt
echo Ending Time is `date`
exit 0
