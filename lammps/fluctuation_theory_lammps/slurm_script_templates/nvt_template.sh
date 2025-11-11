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
export OMP_NUM_THREADS=$${SLURM_CPUS_ON_NODE}
mpirun -np $${SLURM_JOB_NUM_NODES} lmp_mpi -in in_modified.nvt
echo Ending Time is `date`
exit 0
