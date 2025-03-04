# Replaces these headers with the proper configuration for your specific cluster
#SBATCH --job-name=${job_name}_nve
#SBATCH --partition=thompson,sixhour
#SBATCH --output=logs/${job_name}_nve_%A_%a.out
#SBATCH --nodes=2
#SBATCH --constraint=avx512
#SBATCH --array=1
#SBATCH --ntasks-per-node=10
#SBATCH --time=6:00:00
#SBATCH --array=1-${num_restarts}