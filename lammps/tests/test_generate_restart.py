import os
import shutil
from importlib import resources
import tests as tests_package
from  fluctuation_theory_lammps.generate_checkpoints import RestartGenerator
from fluctuation_theory_lammps.run_nves import NVERunner
# TODO:
# test all the options of generate nve
# test the exepctions of generate nve
# test the aveaging code


def load_asset(filename: str) -> str:
    return resources.files(tests_package).joinpath("assets", filename)
def files_match(matching_files):
    for (f1, f2) in matching_files:
        with open(f1) as expected_file, open(f2) as actual_file:
            assert expected_file.readlines() == actual_file.readlines()
def prepare(tmp_path):
    os.chdir(tmp_path)
    shutil.copy(load_asset("config.json"), tmp_path)
    shutil.copy(load_asset("in.nvt"), tmp_path)
    shutil.copy(load_asset("data.water"), tmp_path)
    RestartGenerator("in.nvt", "config.json")
def test_generate_restart_slurm_script(tmp_path):
    prepare(tmp_path)
    restart_generator = RestartGenerator("in.nvt", "config.json")
    restart_generator.generate_slurm_script()
    matching_files = [(load_asset("Bulk_Water_Example_nvt.sh"), os.path.join(tmp_path, "Bulk_Water_Example_nvt.sh"))]
    files_match(matching_files)
def test_generate_restart_nvt_modified(tmp_path):
    prepare(tmp_path)
    restart_generator = RestartGenerator("in.nvt", "config.json")
    restart_generator.generate()
    matching_files = [(load_asset("in_modified.nvt"), os.path.join(tmp_path, "in_modified.nvt"))]
    files_match(matching_files)
def test_run_nve_generate_script_all(mocker, tmp_path):
    prepare(tmp_path)
    mocker.patch.object(NVERunner, "are_checkpoints_completed", lambda x: True)
    nve_generator = NVERunner("in.nvt", "config.json")
    nve_generator.generate_slurm_script("all")
    with open(load_asset("Bulk_Water_Example_nve.sh")) as expected_file, open(os.path.join(tmp_path, "Bulk_Water_Example_nve.sh")) as actual_file:
        assert expected_file.readlines() == actual_file.readlines()
def test_run_nve(mocker, tmp_path):
    prepare(tmp_path)
    mocker.patch.object(NVERunner, "are_checkpoints_completed", lambda x: True)
    nve_generator = NVERunner("in.nvt", "config.json", 1)
    nve_generator.run_nve()
    matching_files = [(load_asset("in_modified_1.nve"), os.path.join(tmp_path,"nve_lammps_inputs","in_modified_1.nve"))]
    files_match(matching_files)
def test_generate_slurm_script_run_missing(mocker, tmp_path):
    prepare(tmp_path)
    os.mkdir(os.path.join(tmp_path, "trajs"))
    open(os.path.join(tmp_path, "trajs", "traj_1.xyz"), "w")
    mocker.patch.object(NVERunner, "are_checkpoints_completed", lambda x: True)
    nve_generator = NVERunner("in.nvt", "config.json")
    nve_generator.generate_slurm_script("run_missing")
    matching_files = [(load_asset("Bulk_Water_Example_nve_run_missing.sh"), os.path.join(tmp_path, "Bulk_Water_Example_nvt.sh"))]
    files_match(matching_files)