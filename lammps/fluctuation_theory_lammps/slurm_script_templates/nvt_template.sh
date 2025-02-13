#!/bin/bash
${headers}
echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluc_theory_lammps

python -c '
from fluctuation_theory_lammps.generate_checkpoints import RestartGenerator
RestartGenerator("${lammps_file}", "${config_file}").generate()
'
echo Ending Time is `date`
exit 0
