import os
import shutil
from importlib import resources
import tests as tests_package
from  fluctuation_theory_lammps.generate_checkpoints import RestartGenerator
from fluctuation_theory_lammps.run_nves import NVERunner
import json
# TODO:
# test all the options of generate nve
# test the exepctions of generate nve
# test the aveaging code


def load_asset(filename: str) -> str:
    return resources.files(tests_package).joinpath("assets", filename)
def files_match(matching_files):
    for (f1, f2) in matching_files:
        with open(f1) as expected_file, open(f2) as actual_file:
            if str(f1)[-5:] == (".json"):
                assert json.load(expected_file) == json.load(actual_file)
            else:
                assert expected_file.readlines() == actual_file.readlines()
def prepare(tmp_path, enclosing_folder = None):
    os.chdir(tmp_path)
    if enclosing_folder is None:
        enclosing_folder = "."
    shutil.copy(load_asset(os.path.join(enclosing_folder,"config.json")), tmp_path)
    shutil.copy(load_asset(os.path.join(enclosing_folder,"in.nvt")), tmp_path)
    shutil.copy(load_asset(os.path.join(enclosing_folder,"data.water")), tmp_path)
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
def test_generate_restarts_with_group_group(mocker, tmp_path):
    # save names of groups and how to calculate
    prepare(tmp_path, "group_group")
    matching_files = [(load_asset(os.path.join("group_group","config_s2.json")), os.path.join(tmp_path, "config.json"))]
    restart_generator = RestartGenerator("in.nvt", "config.json")
    restart_generator.generate()
    files_match(matching_files)
def test_generate_restarts_with_group_molecule(mocker, tmp_path):
    # add calculate group_group lines to nve lammps file
    prepare(tmp_path, "group_group")
    shutil.copy(load_asset(os.path.join("group_group","config_s2.json")), tmp_path)
    os.rename("config_s2.json", "config.json")
    nve_generator = NVERunner("in.nvt", "config.json", 1)
    mocker.patch.object(NVERunner, "are_checkpoints_completed", lambda x: True)
    nve_generator.run_nve()
    matching_files = [(load_asset(os.path.join("group_group","in_modified_1.nve")), os.path.join(tmp_path,"nve_lammps_inputs","in_modified_1.nve"))]
    files_match(matching_files)