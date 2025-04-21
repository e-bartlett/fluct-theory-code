#!/bin/bash
# Replaces these headers with the proper configuration for your specific cluster

#SBATCH --job-name=${job_name}
#SBATCH --partition=sixhour
#SBATCH --output=logs/averaging_%A.out
#SBATCH --nodes=5
#SBATCH --ntasks-per-node=20
#SBATCH --time=6:00:00