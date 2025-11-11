#!/bin/bash
${headers}

echo Time is `date`
echo Directory is `pwd`

module purge
source activate base
conda activate fluc_theory_lammps


# replace with the paths to your input files
python <<EOF
from fluctuation_theory_lammps.run_nves import NVERunner
NVERunner("${lammps_file}", "${config_file}", $${SLURM_ARRAY_TASK_ID}, debug=${debug}).run_nve()
EOF
module load lammps
export OMP_NUM_THREADS=$${SLURM_CPUS_ON_NODE}
mpirun -np $${SLURM_ARRAY_TASK_COUNT} lmp_mpi -in nve_lammps_inputs/in_modified_$${SLURM_ARRAY_TASK_ID}.nve
get_energy logs/lammps_log_$${SLURM_ARRAY_TASK_ID} energies/energy_$${SLURM_ARRAY_TASK_ID}.txt
# compute properties from the trajs
${compute_properties_commands}


echo Ending Time is `date`
exit 0
