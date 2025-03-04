#SBATCH --job-name=${job_name}
#SBATCH --partition=thompson
#SBATCH --output=logs/${job_name}_nvt_%A.out
#SBATCH --nodes=2
#SBATCH --array=1
#SBATCH --ntasks-per-node=10 
#SBATCH --time=18:00:00