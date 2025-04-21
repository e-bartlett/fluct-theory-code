#!/bin/bash
#SBATCH --job-name=nvt_traj_jobs_array_${job_name}
#SBATCH --partition=sixhour
#SBATCH --output=${log_dir}/nvt_${job_name}.log
#SBATCH --nodes=1
#SBATCH --array=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu          
#SBATCH --constraint=double
#SBATCH --time=6:00:00

# activate conda environment with openmm
echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate fluctuation_theory

python -c '
import importlib.util 
import sys
spec = importlib.util.spec_from_file_location("package", "${subclass_file_path}")
package = importlib.util.module_from_spec(spec)
sys.modules["package"] = package
spec.loader.exec_module(package)

package.${subclass_name}("${config_file}").run()
'

echo Ending Time is `date`
exit 0
