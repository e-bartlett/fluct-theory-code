#!/bin/bash
${headers}
echo Time is `date`
echo Directory is `pwd`

module purge
module load lammps
source activate base
conda activate fluc_theory_lammps

python -c '
from fluctuation_theory_lammps.generate_checkpoints import RestartGenerator
RestartGenerator("${lammps_file}", "${config_file}").generate()
'
export OMP_NUM_THREADS=$${SLURM_ARRAY_TASK_ID}
mpirun -np $${SLURM_NTASKS} lmp_mpi -in in_modified.nvt
echo Ending Time is `date`
exit 0
