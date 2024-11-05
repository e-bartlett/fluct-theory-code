#!/bin/sh
# replace these headers with the proper configuration for your specific cluster in order to run an NVT simulation
#SBATCH --job-name=nvt
#SBATCH --partition=thompson
#SBATCH --output=logs/nvt_%A.out
#SBATCH --nodes=20
#SBATCH --array=1
#SBATCH --ntasks-per-node=1
#SBATCH --constraint=double
#SBATCH --time=3:00:00