#!/bin/bash
${headers}

echo Time is `date`
echo Directory is `pwd`

module purge
source activate base
conda activate fluc_theory_lammps

${compute_properties_commands}

echo Ending Time is `date`
exit 0
