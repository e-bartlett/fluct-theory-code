#!/bin/bash
#SBATCH --job-name=nve_traj_jobs_array_${sequence}
#SBATCH --output=${log_dir}_%A_%a.log
#SBATCH --array=0-${last_job_number}
#SBATCH --partition=sixhour,thompson
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=4
#SBATCH --constraint=ib
#SBATCH --time=6:00:00

echo Time is `date`
echo Directory is `pwd`

source activate base
conda activate md

which conda
which python

run_single_job() {
  local job_id=$$((SLURM_ARRAY_TASK_ID * $num_jobs_per_script + $$1))
  local CHECKPOINTFOLDER=${checkpoints_folder}
  local CHECKPOINT="$${CHECKPOINTFOLDER}/checkpoint_$${job_id}"
  local SAVEDIR=${traj_save_dir}
  # ENERGYFOLDER="nve_tra/home/i007s230/scratch/summer2024/protein_water_simulation/openmm_outputs/LL/2024-06-27_14:44:58_checkpointsjs_from_urea_energies"
  # call openmm with the job_id
  mkdir ${energy_ouput_dir}
  local OUTPUTFILE_DECOMPOSITION="${energy_ouput_dir}/energy_decomposition_from_checkpoint_$${job_id}"
  local OUTPUTFILE_INTERACTION="${energy_ouput_dir}/interaction_energy_from_checkpoint_$${job_id}"


  # python /home/i007s230/scratch/summer2024/optimizing_nve_workflow/get_interaction_energies_template.py ${base_dir} ${config_file} $$CHECKPOINT $$OUTPUTFILE_INTERACTION
  # python /home/i007s230/scratch/summer2024/optimizing_nve_workflow/get_energies_from_checkpoints_template.py ${base_dir} ${config_file} $$CHECKPOINT $$OUTPUTFILE_DECOMPOSITION
  # python /home/i007s230/scratch/summer2024/optimizing_nve_workflow/nves_template.py ${base_dir} ${config_file} --checkpoints_folder $$CHECKPOINTFOLDER --save_dir $$SAVEDIR --job_id $$job_id


  local TRAJFILE="$${SAVEDIR}/nve_traj_from_checkpoint_$${job_id}.xtc"
  # OUTPUTFILEUREA="/home/i007s230/scratch/summer2024/OpenMM_2M_TMAO_simulation/openmm_outputs/msds/msds_tmao_6_14/tmao_msds_from_traj_${job_id}.txt"
  local OUTPUTFILEWATER="${base_dir}/openmm_outputs/msds_water/msds_$${job_id}"
  local OUTPUTFILEdipeptide="${base_dir}/openmm_outputs/msds_dipeptide/msds_$${job_id}"
  local OUTPUTFILE_end_to_end_distance="${base_dir}/openmm_outputs/nvt_end_to_end_dipeptide_distances/$${job_id}.txt"
  local OUTPUTFILE_radius_of_gyration="${base_dir}/openmm_outputs/radius_of_gyration/$${job_id}.txt"
  local OUTPUTFILE_osmolyte_dipeptide_distances="${base_dir}/openmm_outputs/nvt_osmolyte_dipeptide_distances/$${job_id}.txt"

  mkdir ${base_dir}/openmm_outputs/msds_water
  mkdir ${base_dir}/openmm_outputs/msds_dipeptide
  mkdir ${base_dir}/openmm_outputs/nvt_end_to_end_dipeptide_distances
  mkdir ${base_dir}/openmm_outputs/radius_of_gyration
  mkdir ${base_dir}/openmm_outputs/nvt_osmolyte_dipeptide_distances
  
  # calculate difuffsion of water and urea
  # julia /home/i007s230/scratch/summer2024/calculating_diffusion_of_water/calculate_diffusion_multiple_t0s.jl $$TRAJFILE 1 0 ${pdb_file} A HOH $$OUTPUTFILEWATER
  # julia /home/i007s230/scratch/summer2024/calculating_diffusion_of_water/calculate_diffusion_multiple_t0s.jl $TRAJFILE 1 0 ${pdb_file} B LL $OUTPUTFILEdipeptide
  # calculate conformational properties
  # julia /home/i007s230/scratch/summer2024/calculating_diffusion_of_water/calculating_dipeptide_osmoylte_distance.jl $TRAJFILE B C ${pdb_file} $$OUTPUTFILE_osmolyte_dipeptide_distances
  julia /home/i007s230/scratch/summer2024/calculating_diffusion_of_water/dipeptide_end_to_end_distance.jl $TRAJFILE B ${pdb_file} $$OUTPUTFILE_end_to_end_distance
  # julia /home/i007s230/scratch/summer2024/calculating_diffusion_of_water/dipeptide_radius_of_gyration.jl $TRAJFILE B LL ${pdb_file} $$OUTPUTFILE_radius_of_gyration
}
export -f run_single_job

parallel -j 5 'run_single_job {} > logs/output_$$(({}+$${SLURM_ARRAY_TASK_ID} * $num_jobs_per_script))' ::: $$(seq 0 $$(($num_jobs_per_script - 1)))

echo Ending Time is `date`
exit 0