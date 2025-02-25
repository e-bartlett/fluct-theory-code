#SBATCH --job-name=${job_name}
#SBATCH --partition=sixhour
#SBATCH --output=logs/${job_name}_nvt_%A.out
#SBATCH --nodes=2
#SBATCH --array=1
#SBATCH --ntasks-per-node=5       
#SBATCH --constraint=double
#SBATCH --time=6:00:00