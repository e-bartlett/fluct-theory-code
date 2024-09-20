#!/bin/bash
#SBATCH --job-name=npt_${sequence}
#SBATCH --partition=sixhour
#SBATCH --output=${logfile}
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu          
#SBATCH --constraint=double
#SBATCH --time=6:00:00


# activate conda environment with openmm
echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate md

which conda
which python


python /home/i007s230/scratch/summer2024/optimizing_nve_workflow/npt_template.py ${base_dir} ${config_file}

echo Ending Time is `date`
exit 0
